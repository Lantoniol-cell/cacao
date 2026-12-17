"""Point 19 du protocole : LASSO puis OLS (rendements, volatilite), Logistic LASSO (sens), analyse contemporaine.

Entrees : data/processed/dataset_quotidien.parquet ; bbg_serie_negociable.parquet (robustesse seulement)
Sorties : outputs/metriques/lasso_*.csv et lasso_predictions.parquet
Usage : PYTHONPATH=src .venv/Scripts/python.exe -u scripts/54_lasso_ols.py
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import balanced_accuracy_score, log_loss, roc_auc_score

from cacao.lasso import (GRAINE, Pli, benjamini_hochberg, candidates, holm, logit_l1, newey_west, ols,
                         p_bootstrap, p_student)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/metriques"
H_R, H_V, ANNEES = (1, 5, 20, 60, 120), (5, 20, 60, 120), range(2010, 2027)
PERIODES = {"developpement": (2010, 2021), "finale": (2022, 2026), "ensemble": (2010, 2026),
            "calme": (2010, 2023), "crise": (2024, 2026)}
N_PLACEBO, DECALAGE_MIN, FENETRE_GLISSANTE, COUPE = 50, 504, 2520, 2015
HAR = ["cacao_logvol5", "cacao_logvol20", "cacao_logvol60"]
BENCH = {"rendement": ["marche_aleatoire", "moyenne"], "volatilite": ["moyenne", "volatilite_passee", "har"]}


def cibles(d: pd.DataFrame) -> dict:
    y = {("rendement", h): d[f"cible_rendement_{h}"] for h in H_R}
    y |= {("volatilite", h): np.log(d[f"cible_vol_{h}"]) for h in H_V}
    return y


def cibles_negociables(index: pd.DatetimeIndex) -> dict:
    b = pd.read_parquet(ROOT / "data/processed/bbg_serie_negociable.parquet")
    r = np.log1p(b.loc[b["bourse"] == "ny", "rendement"]).reindex(index)
    c = r.fillna(0).cumsum()
    y = {("rendement", h): c.shift(-h) - c for h in H_R}
    return y | {("volatilite", h): np.log(r.rolling(h, min_periods=max(4, int(.9 * h))).std().shift(-h) * np.sqrt(252)) for h in H_V}


def decaler(v: np.ndarray, k: int) -> np.ndarray:
    """Decalage circulaire sur la partie connue de la cible."""
    ok, s = np.isfinite(v), v.copy()
    s[ok] = np.roll(v[ok], k)
    return s


def un_pli(A, A_sans, noms, annees, annee, h, Y, Yn, sens, logvol_h, placebo):
    """Tout ce qui concerne une annee de test et un horizon."""
    test = np.flatnonzero(annees == annee)
    n = test[0] - h
    sortie = {"pred": [], "plis": [], "sel": [], "placebo": []}
    pli = Pli(A[:n], h)
    glissant = Pli(A[max(0, n - FENETRE_GLISSANTE):n], h)
    sans = Pli(A_sans[:n], h)
    har_c = [noms.index(c) for c in HAR]
    H = A[:, har_c]
    for cible, y in Y.items():
        ok = np.flatnonzero(np.isfinite(y[:n]))
        # Les cibles sont completes sur l'entrainement : seule la fin d'echantillon manque.
        assert len(ok) == n, (cible, h, annee, n - len(ok))
        f = pli.ajuster(y[:n])
        p = {"obs": y[test]}
        p["lasso"], p["ols"] = pli.prevoir(f, A[test])
        p["moyenne"] = np.full(len(test), y[:n].mean())
        if cible == "rendement":
            p["marche_aleatoire"] = np.zeros(len(test))
        else:
            p["volatilite_passee"] = logvol_h[test]
            g = np.isfinite(H[:n]).all(axis=1)
            b = ols(H[:n][g], y[:n][g])
            p["har"] = b[0] + H[test] @ b[1:]
        fs = pli.ajuster(y[:n], un_se=True)
        p["rob_1se"] = pli.prevoir(fs, A[test])[1]
        a = max(0, n - FENETRE_GLISSANTE)
        p["rob_glissante"] = glissant.prevoir(glissant.ajuster(y[a:n]), A[test])[1]
        p["rob_sans_passe_cacao"] = sans.prevoir(sans.ajuster(y[:n]), A_sans[test])[1]
        yn = np.where(np.isfinite(Yn[cible][:n]), Yn[cible][:n], np.nanmean(Yn[cible][:n]))
        fn = pli.ajuster(yn)
        p["neg_obs"], p["neg_ols"] = Yn[cible][test], pli.prevoir(fn, A[test])[1]
        p["neg_moyenne"] = np.full(len(test), yn.mean())
        if cible == "volatilite":
            g = np.isfinite(H[:n]).all(axis=1)
            b = ols(H[:n][g], yn[g])
            p["neg_har"] = b[0] + H[test] @ b[1:]
        sortie["pred"].append(pd.DataFrame(p).assign(cible=cible, horizon=h, ligne=test))
        sortie["plis"].append({"cible": cible, "horizon": h, "annee": annee, "n_entrainement": n,
                               "n_candidates": pli.p.n_avant_corr, "n_apres_correlation": len(pli.p.cols),
                               "lambda": f["lambda"], "n_retenues": len(f["cols"]), "n_retenues_1se": len(fs["cols"])})
        for c in pli.p.cols:
            sortie["sel"].append((cible, h, annee, noms[c], 0.0, 0.0))
        rang = {c: i for i, c in enumerate(f["cols"])}
        debut = len(sortie["sel"]) - len(pli.p.cols)
        for i, c in enumerate(pli.p.cols):
            if c in rang:
                sortie["sel"][debut + i] = (cible, h, annee, noms[c], f["lasso"][rang[c]], f["ols"][1 + rang[c]])
        compte = np.zeros((len(placebo), len(noms)), bool)
        for j, k in enumerate(placebo):
            compte[j, pli.ajuster(decaler(y, k)[:n])["cols"]] = True
        sortie["placebo"].append((cible, h, annee, compte))
    if sens is not None:
        y = sens[:n].astype(int)
        m, c = logit_l1(pli, y)
        s = np.flatnonzero(np.abs(m.coef_[0]) > 1e-8)
        sortie["pred"].append(pd.DataFrame({"obs": sens[test], "logit": m.predict_proba(pli.p.appliquer(A[test]))[:, 1],
                                            "frequence": y.mean()}).assign(cible="sens", horizon=h, ligne=test))
        sortie["plis"].append({"cible": "sens", "horizon": h, "annee": annee, "n_entrainement": n,
                               "n_candidates": pli.p.n_avant_corr, "n_apres_correlation": len(pli.p.cols),
                               "lambda": 1 / (c * n), "n_retenues": len(s)})
        sortie["sel"] += [("sens", h, annee, noms[c], m.coef_[0][i], np.nan) for i, c in enumerate(pli.p.cols)]
    return sortie


def auc_par_annee(x: pd.DataFrame) -> float:
    """AUC moyenne des annees ou le modele retient au moins une variable.

    Un modele sans variable donne une probabilite constante par annee : comparer ces constantes
    entre annees ne mesure pas un pouvoir de classement.
    """
    v = [roc_auc_score(g.obs, g.logit) for _, g in x.groupby(x.date.dt.year) if g.logit.std() > 1e-9 and g.obs.nunique() == 2]
    return float(np.mean(v)) if v else np.nan


def metriques(P: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for (cible, h), g in P.groupby(["cible", "horizon"]):
        for per, (a, b) in PERIODES.items():
            x = g[(g.date.dt.year >= a) & (g.date.dt.year <= b)].dropna(subset=["obs"])
            base = {"cible": cible, "horizon": h, "periode": per, "n": len(x), "fenetres_independantes": len(x) // h}
            if cible == "sens":
                for m in ("logit", "frequence"):
                    lignes.append(base | {"modele": m, "perte_log": log_loss(x.obs, x[m], labels=[0, 1]),
                                          "auc": auc_par_annee(x) if m == "logit" else np.nan,
                                          "exactitude_equilibree": balanced_accuracy_score(x.obs, x[m] > .5)})
                continue
            for m in ["ols", "lasso"] + BENCH[cible]:
                e = x.obs - x[m]
                l = base | {"modele": m, "rmse": np.sqrt((e ** 2).mean()), "mae": e.abs().mean()}
                for r in BENCH[cible]:
                    l[f"r2_hors_ech_vs_{r}"] = 1 - (e ** 2).sum() / ((x.obs - x[r]) ** 2).sum()
                lignes.append(l)
    return pd.DataFrame(lignes)


def decisions(P: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for (cible, h), g in P.groupby(["cible", "horizon"]):
        g = g.dropna(subset=["obs"]).sort_values("date")
        modele, refs = ("logit", ["frequence"]) if cible == "sens" else ("ols", BENCH[cible])

        def perte(x, m):
            if cible == "sens":
                return -np.log(np.where(x.obs == 1, x[m], 1 - x[m]).clip(1e-6))
            return ((x.obs - x[m]) ** 2).to_numpy()
        fin, dev = g[g.date.dt.year >= 2022], g[g.date.dt.year <= 2021]
        res = []
        for r in refs:
            gain = perte(fin, r) - perte(fin, modele)
            p, bas, haut = p_bootstrap(gain, max(20, h))
            res.append((p, r, 1 - perte(fin, modele).mean() / perte(fin, r).mean(),
                        1 - perte(dev, modele).mean() / perte(dev, r).mean(),
                        bas / perte(fin, r).mean(), haut / perte(fin, r).mean()))
        # Decision : plus grande valeur p (protocole). Affichage : benchmark a l'erreur finale la plus faible.
        p_max, pire = max(x[0] for x in res), min(res, key=lambda x: x[2])
        lignes.append({"cible": cible, "horizon": h, "modele": modele, "benchmark_le_plus_dur": pire[1],
                       "gain_final": pire[2], "gain_final_ic_bas": pire[4], "gain_final_ic_haut": pire[5],
                       "gain_developpement_min": min(x[3] for x in res), "p": p_max, "n_final": len(fin),
                       "fenetres_independantes": len(fin) // h})
    t = pd.DataFrame(lignes)
    t["p_holm"] = holm(t["p"])
    t["performant"] = (t["p_holm"] < 0.05) & (t["gain_developpement_min"] > 0) & (t["gain_final"] > 0)
    return t


def coefficients(A, noms, y, annees, h, cible, ddl_h):
    """Inference exploratoire (tout l'echantillon) et valide (selection avant fin 2015, estimation ensuite)."""
    lignes, diag = [], []
    ok = np.flatnonzero(np.isfinite(y))
    L = max(5, h if ddl_h > 1 else 5)
    tout = Pli(A[ok], h if ddl_h > 1 else 0)
    f = tout.ajuster(y[ok])
    chemin = pd.DataFrame({"cible": cible, "horizon": h, "lambda": f["lambdas"], "eqm_cv": f["cv"], "eqm_cv_se": f["cv_se"],
                           "n_retenues": (np.abs(f["chemin"]) > 1e-10).sum(axis=0),
                           "choisi": np.arange(len(f["cv"])) == f["i_min"], "choisi_1se": np.arange(len(f["cv"])) == f["i_1se"]})
    trace = pd.DataFrame([(cible, h, noms[tout.p.cols[j]], l, b) for j in np.flatnonzero(np.abs(f["chemin"]).max(axis=1) > 1e-10)
                          for l, b in zip(f["lambdas"], f["chemin"][j])], columns=["cible", "horizon", "variable", "lambda", "coef"])

    def estimer(Z, yy, cols, sd, lasso, type_):
        n, k = len(yy), len(cols)
        if k == 0:
            diag.append({"cible": cible, "horizon": h, "inference": type_, "n": n, "k": 0, "r2": 0.0, "r2_ajuste": 0.0})
            return
        r = newey_west(Z, yy, L)
        ddl = n / ddl_h - k - 1
        t = r["b"][1:] / r["se"][1:]
        from scipy.stats import t as loi
        juste = ddl >= 10
        q = loi.ppf(.975, ddl) if juste else np.nan
        p = p_student(t, ddl) if juste else np.full(k, np.nan)
        e = r["residus"]
        diag.append({"cible": cible, "horizon": h, "inference": type_, "n": n, "k": k, "ddl": ddl,
                     **{c: r[c] for c in ("r2", "r2_ajuste", "rmse", "mae", "durbin_watson")}, "vif_max": r["vif"].max(),
                     "autocorrelation_residus_h": np.corrcoef(e[ddl_h:], e[:-ddl_h])[0, 1]})
        for j, c in enumerate(cols):
            lignes.append({"cible": cible, "horizon": h, "inference": type_, "variable": noms[c], "lasso": lasso[j],
                           "ols": r["b"][1 + j], "se": r["se"][1 + j], "ic_bas": r["b"][1 + j] - q * r["se"][1 + j],
                           "ic_haut": r["b"][1 + j] + q * r["se"][1 + j], "p": p[j], "vif": r["vif"][j], "ecart_type_variable": sd[j]})

    estimer(tout.p.Z[:, f["sel"]], y[ok], f["cols"], tout.p.sd[f["sel"]], f["lasso"], "exploratoire")
    i2 = np.flatnonzero((annees > COUPE) & np.isfinite(y))
    saut = h if ddl_h > 1 else 0
    avant = np.flatnonzero((annees <= COUPE) & np.isfinite(y))
    avant = avant[:len(avant) - saut]
    moitie = Pli(A[avant], saut)
    g = moitie.ajuster(y[avant])
    Z2 = moitie.p.appliquer(A[i2])[:, g["sel"]]
    bouge = Z2.std(axis=0) > 1e-8 if len(g["sel"]) else np.array([], bool)
    estimer(Z2[:, bouge], y[i2], g["cols"][bouge], moitie.p.sd[g["sel"]][bouge], g["lasso"][bouge], "valide")
    return lignes, diag, chemin, trace


def principal() -> None:
    t0 = time.time()
    d = pd.read_parquet(ROOT / "data/processed/dataset_quotidien.parquet")
    X, fiche = candidates(d)
    fiche.reset_index().to_csv(OUT / "lasso_candidates.csv", index=False)
    noms, A, annees = list(X), X.to_numpy(float), d.index.year.to_numpy()
    Y, Yn = cibles(d), cibles_negociables(d.index)
    A_sans = np.where((fiche["bloc"] == "passe_cacao").to_numpy(), np.nan, A)
    r = np.log(d["cacao_close"]).diff()
    placebo = np.random.default_rng(GRAINE).integers(DECALAGE_MIN, len(d) - 120 - DECALAGE_MIN, N_PLACEBO)

    taches = []
    for h in H_R:
        yy = {c: y.to_numpy() for (c, k), y in Y.items() if k == h}
        # Les toutes premieres volatilites futures sont connues des la premiere seance : aucune ligne a retirer.
        yn = {c: y.to_numpy() for (c, k), y in Yn.items() if k == h}
        lv = np.log(r.rolling(h).std() * np.sqrt(252)).to_numpy() if h > 1 else None
        taches += [delayed(un_pli)(A, A_sans, noms, annees, a, h, yy, yn, d[f"cible_hausse_{h}"].to_numpy(), lv, placebo)
                   for a in reversed(ANNEES)]
    res = Parallel(n_jobs=7, verbose=5)(taches)
    print(f"plis faits : {(time.time() - t0) / 60:.1f} min", flush=True)

    P = pd.concat([p for s in res for p in s["pred"]], ignore_index=True)
    P["date"] = d.index[P["ligne"]]
    P = P.drop(columns="ligne").sort_values(["cible", "horizon", "date"]).reset_index(drop=True)
    # Les colonnes neg_ viennent de prix Bloomberg sous licence : fichier complet dans data/ (jamais publie).
    P.to_parquet(ROOT / "data/processed/lasso_predictions_complet.parquet", index=False)
    P.loc[:, ~P.columns.str.startswith("neg_")].to_parquet(OUT / "lasso_predictions.parquet", index=False)
    metriques(P).to_csv(OUT / "lasso_metriques.csv", index=False)
    D = decisions(P)
    D.to_csv(OUT / "lasso_decisions.csv", index=False)
    pd.DataFrame([x for s in res for x in s["plis"]]).sort_values(["cible", "horizon", "annee"]).to_csv(OUT / "lasso_plis.csv", index=False)
    S = pd.DataFrame([x for s in res for x in s["sel"]], columns=["cible", "horizon", "annee", "variable", "lasso", "ols"])
    S[S["lasso"] != 0].sort_values(["cible", "horizon", "variable", "annee"]).to_csv(OUT / "lasso_selections.csv", index=False)

    # Robustesse : meme mesure, memes periodes.
    lignes = []
    for (cible, h), g in P[P.cible != "sens"].groupby(["cible", "horizon"]):
        ref = "moyenne" if cible == "rendement" else "har"
        for per in ("developpement", "finale", "ensemble"):
            a, b = PERIODES[per]
            x = g[(g.date.dt.year >= a) & (g.date.dt.year <= b)]
            for m, o, rr in (("ols", "obs", ref), ("rob_1se", "obs", ref), ("rob_glissante", "obs", ref),
                             ("rob_sans_passe_cacao", "obs", ref), ("neg_ols", "neg_obs", f"neg_{ref}")):
                z = x[[o, m, rr]].dropna()
                lignes.append({"cible": cible, "horizon": h, "periode": per, "variante": m, "reference": ref,
                               "r2_hors_ech": 1 - ((z[o] - z[m]) ** 2).sum() / ((z[o] - z[rr]) ** 2).sum()})
    pd.DataFrame(lignes).to_csv(OUT / "lasso_robustesse.csv", index=False)

    # Coefficients : exploratoires et valides, puis analyse contemporaine.
    lots = Parallel(n_jobs=7)(delayed(coefficients)(A, noms, y.to_numpy(), annees, h, c, h) for (c, h), y in Y.items())
    fen = [c for c in noms if fiche.bloc[c] == "facteur" and not c.endswith(("_r60", "_d60", "_v60", "_d63"))]
    lignes_c = np.arange(len(d) - 1, 251, -20)[::-1]
    Ac, yc, an = X[fen].to_numpy(float)[lignes_c], np.log(d["cacao_close"]).diff(20).to_numpy()[lignes_c], annees[lignes_c]
    lots.append(coefficients(Ac, fen, yc, an, 20, "contemporain", 1))
    preds = []
    for a in ANNEES:
        te, tr = np.flatnonzero(an == a), np.flatnonzero(an < a)
        pli = Pli(Ac[tr], 0)
        f = pli.ajuster(yc[tr])
        preds.append(pd.DataFrame({"date": d.index[lignes_c[te]], "obs": yc[te], "ols": pli.prevoir(f, Ac[te])[1],
                                   "lasso": pli.prevoir(f, Ac[te])[0], "moyenne": yc[tr].mean()}))
    pc = pd.concat(preds)
    pc.to_csv(OUT / "lasso_contemporain_predictions.csv", index=False)
    C = pd.DataFrame([x for l in lots for x in l[0]])
    C["famille"] = C["variable"].map(fiche["famille"])
    C["p_bh"] = C.groupby(["cible", "horizon", "inference"])["p"].transform(lambda s: benjamini_hochberg(s.to_numpy()))
    C.to_csv(OUT / "lasso_coefficients.csv", index=False)
    pd.DataFrame([x for l in lots for x in l[1]]).to_csv(OUT / "lasso_diagnostics.csv", index=False)
    pd.concat([l[2] for l in lots]).to_csv(OUT / "lasso_lambda.csv", index=False)
    pd.concat([l[3] for l in lots]).to_csv(OUT / "lasso_chemin.csv", index=False)

    # Stabilite, seuil de bruit et classement des variables.
    g = S.assign(ret=S["lasso"] != 0, pos=S["lasso"] > 0, neg=S["lasso"] < 0).groupby(["cible", "horizon", "variable"])
    V = g.agg(plis_candidate=("ret", "size"), plis_retenue=("ret", "sum"), pos=("pos", "sum"), neg=("neg", "sum")).reset_index()
    V["frequence"] = V["plis_retenue"] / V["plis_candidate"]
    V["signe"] = np.where(V.plis_retenue == 0, 0, np.where(V.pos >= V.neg, 1, -1))
    V["constance_signe"] = V[["pos", "neg"]].max(axis=1) / V["plis_retenue"].where(V["plis_retenue"] > 0)
    moy = S[S["lasso"] != 0].groupby(["cible", "horizon", "variable"])[["lasso", "ols"]].mean().add_suffix("_moyen")
    V = V.merge(moy.reset_index(), how="left", on=["cible", "horizon", "variable"])
    cumul = {}
    for s in res:
        for c, h, a, m in s["placebo"]:
            cumul[(c, h)] = cumul.get((c, h), 0) + m.astype(int)
    pl, bruit = [], []
    rang = {v: i for i, v in enumerate(noms)}
    for (c, h), m in cumul.items():
        s = V[(V.cible == c) & (V.horizon == h)]
        fr = m[:, [rang[v] for v in s.variable]] / s.plis_candidate.to_numpy()
        pl.append(pd.DataFrame({"cible": c, "horizon": h, "variable": s.variable.to_numpy(),
                                "seuil_bruit": np.percentile(fr, 95, axis=0), "frequence_bruit_moyenne": fr.mean(axis=0)}))
        jugees = (s.plis_candidate >= 8).to_numpy()
        stables = (fr[:, jugees] >= .8).sum(axis=1)
        obs = int((s.frequence[jugees] >= .8).sum())
        bruit.append({"cible": c, "horizon": h, "stables_observees": obs, "stables_bruit_mediane": np.median(stables),
                      "stables_bruit_p95": np.percentile(stables, 95), "p_placebo": (1 + (stables >= obs).sum()) / (1 + len(stables)),
                      "retenues_par_pli": s.plis_retenue.sum() / 17, "retenues_par_pli_bruit": m.sum(axis=1).mean() / 17})
    V = V.merge(pd.concat(pl), how="left", on=["cible", "horizon", "variable"])
    val = C[C.inference == "valide"].set_index(["cible", "horizon", "variable"])
    cle = pd.MultiIndex.from_frame(V[["cible", "horizon", "variable"]])
    for a, b in (("ols", "ols_valide"), ("p_bh", "p_valide_bh"), ("se", "se_valide")):
        V[b] = val[a].reindex(cle).to_numpy()
    V["famille"] = V["variable"].map(fiche["famille"])
    V["stable"] = (V.plis_candidate >= 8) & (V.frequence >= .8)
    V["au_dessus_du_bruit"] = V.frequence > V.seuil_bruit
    V["robuste"] = V.stable & V.au_dessus_du_bruit & (V.constance_signe >= .9) & (V.p_valide_bh < .05) \
        & (np.sign(V.ols_valide) == V.signe)
    V.drop(columns=["pos", "neg"]).to_csv(OUT / "lasso_variables.csv", index=False)
    pd.DataFrame(bruit).to_csv(OUT / "lasso_bruit.csv", index=False)
    F = V.groupby(["cible", "horizon", "famille"]).agg(candidates=("variable", "size"), selections=("plis_retenue", "sum"),
                                                       possibles=("plis_candidate", "sum"), stables=("stable", "sum"),
                                                       robustes=("robuste", "sum"), bruit=("frequence_bruit_moyenne", "mean")).reset_index()
    F["taux"] = F.selections / F.possibles
    F.to_csv(OUT / "lasso_familles.csv", index=False)
    print(D.round(4).to_string(index=False))
    print(f"termine : {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    principal()
