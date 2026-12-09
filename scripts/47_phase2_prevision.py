"""Phase 2 experimentale (protocole.md, point 14) : prevision du prix, intervalles,
fenetres d'entrainement et competition de modeles.

Le protocole initial et ses resultats ne sont pas modifies. Meme validation annuelle
2010-2026, purge de h seances, memes variables construire(d, h), memes delais.

Sorties dans outputs/metriques/ :
- phase2_predictions.parquet : log-rendements prevus par configuration et horizon ;
- phase2_scores.csv : mesures par configuration, horizon et situation ;
- phase2_comparaisons.csv : ecart a la marche aleatoire, bootstrap 99 %, Benjamini-Hochberg ;
- phase2_intervalles.csv : couverture et largeur des intervalles, calibration ;
- phase2_direction.csv : mesures de classification du sens ;
- phase2_volatilite.csv : HAR selon la fenetre d'entrainement.

Usage : PYTHONPATH=src .venv/Scripts/python.exe -u scripts/47_phase2_prevision.py
"""
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNetCV, LinearRegression, RidgeCV
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from cacao.evaluation import GRAINE, boosting, foret, plis
from cacao.variables import FENETRES, construire

warnings.filterwarnings("ignore", category=ConvergenceWarning)
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/metriques"
H, DEBUT, FIN = [1, 5, 20, 60, 120], 2010, 2026
FENETRES_ENT = {"historique": None, "glissante_5ans": 1260, "3_dernieres_annees": 756}
DEMI_VIE = 504
QUANTILES = [0.05, 0.25, 0.5, 0.75, 0.95]


def regime(close: pd.Series) -> pd.Series:
    r = np.log(close).diff()
    vol = r.rolling(60).std()
    seuil = vol.expanding(min_periods=252).quantile(0.8).shift(1)
    return (vol > seuil).fillna(False)


def lineaire(nom: str, h: int):
    cv = TimeSeriesSplit(n_splits=4, gap=h)
    if nom == "ridge":
        modele = RidgeCV(alphas=np.logspace(-2, 4, 13), cv=cv)
    elif nom == "elastic_net":
        modele = ElasticNetCV(l1_ratio=[0.2, 0.5, 0.8], alphas=30, cv=cv, max_iter=5000, random_state=GRAINE)
    else:
        modele = LinearRegression()
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), modele)


def har():
    """HAR : regression lineaire sur les volatilites passees ; les 60 premieres seances sont incompletes."""
    return make_pipeline(SimpleImputer(strategy="median"), LinearRegression())


def ajuster(modele, X, y, poids=None):
    if poids is None:
        return modele.fit(X, y)
    if hasattr(modele, "steps"):
        return modele.fit(X, y, **{f"{modele.steps[-1][0]}__sample_weight": poids})
    return modele.fit(X, y, sample_weight=poids)


def predire_config(X, y, h, fabrique, fenetre="historique", adaptatif=False, par_regime=None):
    """Prevision hors echantillon, annee par annee, avec la fenetre demandee."""
    p = pd.Series(index=X.index, dtype=float)
    for train, test in plis(X.index, DEBUT, FIN, h):
        if FENETRES_ENT.get(fenetre):
            train = train[-FENETRES_ENT[fenetre]:]
        ok = train[y.iloc[train].notna().to_numpy()]
        cols = X.columns[X.iloc[ok].notna().any().to_numpy()]
        poids = None
        if adaptatif:
            age = (ok[-1] - ok).astype(float)
            poids = 0.5 ** (age / DEMI_VIE)
        if par_regime is None:
            m = ajuster(fabrique(), X.iloc[ok][cols], y.iloc[ok], poids)
            p.iloc[test] = m.predict(X.iloc[test][cols])
            continue
        for etat in (True, False):
            tr = ok[par_regime.iloc[ok].to_numpy() == etat]
            te = test[par_regime.iloc[test].to_numpy() == etat]
            if len(te) == 0:
                continue
            tr = tr if len(tr) >= 1000 else ok  # trop peu d'exemples du regime (validation interne impossible) : tout le passe
            m = ajuster(fabrique(), X.iloc[tr][cols], y.iloc[tr])
            p.iloc[te] = m.predict(X.iloc[te][cols])
    return p


def mesures(y, p, P0, masque) -> dict:
    i = masque & y.notna() & p.notna()
    y, p, P0 = y[i], p[i], P0[i]
    if len(y) < 20:
        return {"n": len(y)}
    Pv, Pp = P0 * np.exp(y), P0 * np.exp(p)
    res = {"n": len(y), "rmse_log": float(np.sqrt(((y - p) ** 2).mean())), "mae_usd": float((Pv - Pp).abs().mean()),
           "rmse_usd": float(np.sqrt(((Pv - Pp) ** 2).mean())), "mape_pct": float(((Pv - Pp).abs() / Pv).mean() * 100)}
    if (p != 0).any():
        haut, pred = (y > 0).astype(int), (p > 0).astype(int)
        res |= {"erreur_directionnelle": float((haut != pred).mean()), "exactitude_equilibree": float(balanced_accuracy_score(haut, pred))}
    return res


def blocs(n, taille, alea):
    departs = alea.integers(0, n - taille + 1, n // taille + 1)
    return np.concatenate([np.arange(s, s + taille) for s in departs])[:n]


def ecart_rw(y, p, h, alea, tirages=1000):
    """Gain de RMSE du log-rendement face a la marche aleatoire (positif = modele meilleur)."""
    i = y.notna() & p.notna() & (y.index.year >= DEBUT)
    e_m, e_rw = (y[i] - p[i]).to_numpy(), y[i].to_numpy()
    gain = np.sqrt((e_rw ** 2).mean()) - np.sqrt((e_m ** 2).mean())
    boot = []
    for _ in range(tirages):
        k = blocs(len(e_m), max(20, h), alea)
        boot.append(np.sqrt((e_rw[k] ** 2).mean()) - np.sqrt((e_m[k] ** 2).mean()))
    boot = np.array(boot)
    return gain, np.percentile(boot, 0.5), np.percentile(boot, 99.5), float(2 * norm.sf(abs(gain) / boot.std()))


def main() -> None:
    t0 = time.time()
    d = pd.read_parquet(ROOT / "data/processed/dataset_quotidien.parquet")
    close = d["cacao_close"]
    reg = regime(close)
    alea = np.random.default_rng(GRAINE)
    preds, scores, comps, inter, direc, vols = {}, [], [], [], [], []
    sens_p1 = pd.read_parquet(OUT / "modele_predictions.parquet")

    for h in H:
        X, _ = construire(d, h)
        court, long_ = FENETRES[h]
        y = np.log(close.shift(-h) / close)
        passe = np.log(close / close.shift(h))
        cfg = {"marche_aleatoire": pd.Series(0.0, index=d.index)}
        derive = pd.Series(index=d.index, dtype=float)
        for tr, te in plis(d.index, DEBUT, FIN, h):
            derive.iloc[te] = y.iloc[tr].mean()
        cfg["derive"] = derive
        propres = [f"cacao_close_r{court}", f"cacao_close_r{long_}", f"cacao_vol{court}", f"cacao_vol{long_}"]
        cfg["ar"] = predire_config(X[propres], y, h, lambda: lineaire("ar", h))
        for fen in FENETRES_ENT:
            cfg[f"gb_{fen}"] = predire_config(X, y, h, lambda: boosting(False), fen)
            cfg[f"ridge_{fen}"] = predire_config(X, y, h, lambda: lineaire("ridge", h), fen)
        cfg["gb_adaptatif"] = predire_config(X, y, h, lambda: boosting(False), adaptatif=True)
        cfg["ridge_adaptatif"] = predire_config(X, y, h, lambda: lineaire("ridge", h), adaptatif=True)
        cfg["gb_par_regime"] = predire_config(X, y, h, lambda: boosting(False), par_regime=reg)
        cfg["ridge_par_regime"] = predire_config(X, y, h, lambda: lineaire("ridge", h), par_regime=reg)
        cfg["elastic_net"] = predire_config(X, y, h, lambda: lineaire("elastic_net", h))
        cfg["random_forest"] = predire_config(X, y, h, lambda: foret(False))
        niveau = predire_config(X.assign(prix_du_jour=close), close.shift(-h), h, lambda: boosting(False))
        cfg["gb_prix_direct"] = np.log(niveau / close)
        print(f"h={h} : {len(cfg)} configurations, {(time.time() - t0) / 60:.0f} min", flush=True)

        q = {}
        for qq in QUANTILES:
            q[qq] = predire_config(X, y, h, lambda: HistGradientBoostingRegressor(loss="quantile", quantile=qq, max_iter=300, learning_rate=0.03,
                                                                                    max_depth=3, min_samples_leaf=50, random_state=GRAINE))
        cfg["gb_mediane"] = q[0.5]

        # Situations d'evaluation (definies par le resultat, pour analyser, jamais pour predire).
        dans = pd.Series((d.index.year >= DEBUT) & (d.index.year <= FIN), index=d.index)
        yt = y[dans]
        situations = {"2010-2026": dans, "calme_2010_2023": dans & (d.index.year <= 2023), "crise_2024_2026": dans & (d.index.year >= 2024),
                      "fortes_hausses": dans & (y >= yt.quantile(0.9)), "fortes_baisses": dans & (y <= yt.quantile(0.1)),
                      "retournements": dans & (np.sign(passe) != np.sign(y)) & passe.notna()}
        for nom, p in cfg.items():
            preds[f"h{h}_{nom}"] = p
            for sit, m in situations.items():
                scores.append({"horizon": h, "configuration": nom, "situation": sit, **mesures(y, p, close, m)})
            if nom != "marche_aleatoire":
                g, b, hh, pv = ecart_rw(y, p, h, alea)
                comps.append({"horizon": h, "configuration": nom, "gain_rmse_log": g, "ic99_bas": b, "ic99_haut": hh, "p_value": pv})
            i = dans & y.notna() & p.notna() & (p != 0)
            if i.sum() > 50 and nom != "marche_aleatoire":
                vrai, pred = (y[i] > 0).astype(int), (p[i] > 0).astype(int)
                tn, fp, fn, tp = confusion_matrix(vrai, pred, labels=[0, 1]).ravel()
                direc.append({"horizon": h, "configuration": nom, "exactitude": float((vrai == pred).mean()), "exactitude_equilibree": float(balanced_accuracy_score(vrai, pred)),
                              "precision": float(precision_score(vrai, pred, zero_division=0)), "rappel": float(recall_score(vrai, pred, zero_division=0)),
                              "f1": float(f1_score(vrai, pred, zero_division=0)), "vrais_negatifs": int(tn), "faux_positifs": int(fp), "faux_negatifs": int(fn), "vrais_positifs": int(tp)})
        c = f"sens_{h}_brute_gradient_boosting"
        if c in sens_p1:
            pr = sens_p1[c].reindex(d.index)
            i = dans & y.notna() & pr.notna()
            vrai, pred = (y[i] > 0).astype(int), (pr[i] > 0.5).astype(int)
            tn, fp, fn, tp = confusion_matrix(vrai, pred, labels=[0, 1]).ravel()
            direc.append({"horizon": h, "configuration": "gb_classification_phase1", "exactitude": float((vrai == pred).mean()),
                          "exactitude_equilibree": float(balanced_accuracy_score(vrai, pred)), "precision": float(precision_score(vrai, pred, zero_division=0)),
                          "rappel": float(recall_score(vrai, pred, zero_division=0)), "f1": float(f1_score(vrai, pred, zero_division=0)),
                          "vrais_negatifs": int(tn), "faux_positifs": int(fp), "faux_negatifs": int(fn), "vrais_positifs": int(tp)})

        # Intervalles : quantiles du Gradient Boosting et loi log-normale avec la volatilite du HAR.
        hv = max(h, 5)
        r = np.log(close).diff()
        Z = pd.DataFrame({f"vol{n}": r.rolling(n).std() * np.sqrt(252) for n in (5, 20, 60)})
        yv = d[f"cible_vol_{hv}"]
        sig = predire_config(Z, yv, hv, har)
        largeur = sig * np.sqrt(h / 252)
        preds[f"h{h}_sigma_har"] = sig
        for k, v in q.items():
            preds[f"h{h}_quantile_{int(k * 100)}"] = v
        i = dans & y.notna()
        for nom_int, (bas, haut) in {"gb_quantiles_50": (q[0.25], q[0.75]), "gb_quantiles_90": (q[0.05], q[0.95]),
                                     "har_lognormal_50": (-norm.ppf(0.75) * largeur, norm.ppf(0.75) * largeur),
                                     "har_lognormal_90": (-norm.ppf(0.95) * largeur, norm.ppf(0.95) * largeur)}.items():
            for sit, m in situations.items():
                j = m & i & bas.notna() & haut.notna()
                if j.sum() < 20:
                    continue
                dedans = ((y[j] >= bas[j]) & (y[j] <= haut[j])).mean()
                inter.append({"horizon": h, "intervalle": nom_int, "situation": sit, "nominal": 0.5 if nom_int.endswith("50") else 0.9,
                              "couverture": float(dedans), "largeur_moyenne_pct": float(((np.exp(haut[j]) - np.exp(bas[j])) * 100).mean()), "n": int(j.sum())})
        for niv in np.arange(0.1, 1.0, 0.1):
            z = norm.ppf(0.5 + niv / 2)
            j = i & largeur.notna()
            inter.append({"horizon": h, "intervalle": "har_calibration", "situation": "2010-2026", "nominal": round(float(niv), 1),
                          "couverture": float((y[j].abs() <= z * largeur[j]).mean()), "largeur_moyenne_pct": np.nan, "n": int(j.sum())})

        if h >= 5:
            yvol = d[f"cible_vol_{h}"]
            for fen in list(FENETRES_ENT) + ["adaptatif"]:
                pv = predire_config(Z, yvol, h, har, fen if fen != "adaptatif" else "historique", adaptatif=fen == "adaptatif")
                for sit in ("2010-2026", "calme_2010_2023", "crise_2024_2026"):
                    j = situations[sit] & yvol.notna() & pv.notna()
                    top = j & (yvol >= yvol[j].quantile(0.9))
                    vols.append({"horizon": h, "fenetre": fen, "situation": sit, "rmse": float(np.sqrt(((yvol[j] - pv[j]) ** 2).mean())),
                                 "mae": float((yvol[j] - pv[j]).abs().mean()), "rmse_10pct_plus_agitees": float(np.sqrt(((yvol[top] - pv[top]) ** 2).mean()))})
        print(f"h={h} termine, {(time.time() - t0) / 60:.0f} min", flush=True)

        pd.DataFrame(preds).to_parquet(OUT / "phase2_predictions.parquet")
        pd.DataFrame(scores).to_csv(OUT / "phase2_scores.csv", index=False)
        pd.DataFrame(inter).to_csv(OUT / "phase2_intervalles.csv", index=False)
        pd.DataFrame(direc).to_csv(OUT / "phase2_direction.csv", index=False)
        pd.DataFrame(vols).to_csv(OUT / "phase2_volatilite.csv", index=False)

    c = pd.DataFrame(comps)
    o = c["p_value"].rank(method="first")
    m = len(c)
    seuil = (o / m * 0.05)
    tri = c.assign(seuil=seuil).sort_values("p_value")
    ok = (tri["p_value"] <= tri["seuil"]).to_numpy()
    k = (np.max(np.nonzero(ok)[0]) + 1) if ok.any() else 0
    tri["retenue_fdr"] = np.arange(len(tri)) < k
    c = tri.drop(columns="seuil").sort_index()
    c["bat_marche_aleatoire"] = (c["ic99_bas"] > 0) & c["retenue_fdr"]
    c.to_csv(OUT / "phase2_comparaisons.csv", index=False)
    pd.set_option("display.width", 220, "display.max_columns", None)
    print(c.pivot(index="configuration", columns="horizon", values="gain_rmse_log").round(4).to_string())
    print("Configurations qui battent la marche aleatoire :", c[c["bat_marche_aleatoire"]][["horizon", "configuration", "gain_rmse_log"]].to_string(index=False))
    print(f"Durée {(time.time() - t0) / 60:.0f} min")


if __name__ == "__main__":
    main()
