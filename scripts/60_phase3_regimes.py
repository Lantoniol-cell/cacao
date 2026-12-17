"""V2, phase 3 (protocole, point 23) : regimes de Markov, ruptures, et leur apport a la prevision.

Entrees : celles du script 59 et ses previsions (v2_phase2_predictions)
Sorties : data/processed/v2_phase3_{predictions,regimes}.parquet (hors depot)
          outputs/metriques/v2_phase3_{choix,parametres,identification,episodes,ruptures,decisions,robustesse,
          metriques,par_regime}.csv
Usage : PYTHONPATH=src .venv/Scripts/python.exe scripts/60_phase3_regimes.py
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from cacao.regimes import Markov, lisser, ruptures
from cacao.series import prevoir_ols

ROOT = Path(__file__).resolve().parents[1]
OUT, PROC = ROOT / "outputs/metriques", ROOT / "data/processed"
sys.path.insert(0, str(ROOT / "scripts"))
s59 = importlib.import_module("59_phase2_ar_volatilite")
HORIZONS, ANNEES, BENCH = s59.HORIZONS, s59.ANNEES, s59.BENCH
MODELES = {"rendement": ["ms_ar"], "volatilite": ["ms_volatilite", "har_regimes", "melange"]}


def temps_reel(r: np.ndarray, an: np.ndarray, K: int, annee: int) -> dict:
    """Parametres appris avant le 1er janvier de l'annee, filtre jour par jour pendant l'annee."""
    test = np.flatnonzero(an == annee)
    n = test[0]
    m = Markov(K).ajuster(r[1:n] * 100)
    F, ll = m.filtre(r[1:] * 100)
    return {"annee": annee, "K": K, "test": test, "proba": F[test - 1], "ll": ll[test - 1].sum(), "sig": m.sig * np.sqrt(252),
            "reste": np.diag(m.P), "nu": m.nu, "departs_concordants": m.accord}


def choisir_k(r: np.ndarray, an: np.ndarray, tr: list) -> tuple[int, pd.DataFrame]:
    n = np.flatnonzero(an == 2022)[0]
    t = []
    for K in (2, 3):
        m = Markov(K).ajuster(r[1:n] * 100)
        t.append({"regimes": K, "parametres": m.k, "log_vraisemblance": m.llf, "bic_2005_2021": -2 * m.llf + m.k * np.log(n - 1),
                  "ll_predictive_2010_2021": sum(x["ll"] for x in tr if x["K"] == K and x["annee"] <= 2021),
                  "ll_predictive_2022_2026": sum(x["ll"] for x in tr if x["K"] == K and x["annee"] >= 2022),
                  "volatilites": " / ".join(f"{v:.1f}" for v in m.sig * np.sqrt(252))})
    t = pd.DataFrame(t)
    trois = t["bic_2005_2021"][1] < t["bic_2005_2021"][0] and t["ll_predictive_2010_2021"][1] > t["ll_predictive_2010_2021"][0]
    return (3 if trois else 2), t.assign(retenu=[not trois, trois])


def episodes(x: np.ndarray) -> list[tuple[int, int]]:
    b = np.flatnonzero(np.diff(np.r_[0, x.astype(int), 0]))
    return list(zip(b[::2], b[1::2]))


def identifier(axe, r, tr, K) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Regimes en temps reel, apres coup et par la regle simple du point 11 C, depuis 2010."""
    m = Markov(K).ajuster(r[1:] * 100)
    S = lisser(m.filtre(r[1:] * 100)[0], m.P)
    v = pd.Series(r, index=axe).rolling(60).std()
    regle = v > v.shift(1).expanding(252).quantile(.8)
    reel = pd.concat([pd.Series(x["proba"][:, -1], index=axe[x["test"]]) for x in tr if x["K"] == K]).sort_index()
    J = pd.DataFrame({"proba_temps_reel": reel, "proba_apres_coup": pd.Series(S[:, -1], index=axe[1:]).reindex(reel.index)})
    J["temps_reel"], J["apres_coup"] = J["proba_temps_reel"] > .5, J["proba_apres_coup"] > .5
    J["regle_simple"] = regle.reindex(J.index)
    lignes = []
    for nom in ("temps_reel", "apres_coup", "regle_simple"):
        for per, (a, b) in {"2010-2023": (2010, 2023), "2024-2026": (2024, 2026), "ensemble": (2010, 2026)}.items():
            x = J[(J.index.year >= a) & (J.index.year <= b)]
            d = [j - i for i, j in episodes(x[nom].to_numpy())]
            lignes.append({"classement": nom, "periode": per, "part_agitee": x[nom].mean(), "episodes": len(d),
                           "duree_mediane": np.median(d) if d else 0, "accord_avec_apres_coup": (x[nom] == x["apres_coup"]).mean()})
    ep = []
    for i, j in episodes(J["apres_coup"].to_numpy()):
        if j - i >= 20:
            l = {"debut_apres_coup": J.index[i].date(), "fin_apres_coup": J.index[j - 1].date(), "seances": j - i}
            for nom in ("temps_reel", "regle_simple"):
                vu = np.flatnonzero(J[nom].to_numpy()[i:j])
                l[f"retard_{nom}"] = int(vu[0]) if len(vu) else np.nan
                l[f"part_vue_{nom}"] = J[nom].to_numpy()[i:j].mean()
            ep.append(l)
    par = pd.DataFrame([{"annee_test": x["annee"], "regimes": x["K"], "nu": x["nu"], "departs_concordants": x["departs_concordants"]}
                        | {f"volatilite_{i + 1}": s for i, s in enumerate(x["sig"])} | {f"reste_{i + 1}": s for i, s in enumerate(x["reste"])} for x in tr]
                       + [{"annee_test": 0, "regimes": K, "nu": m.nu, "departs_concordants": m.accord}
                          | {f"volatilite_{i + 1}": s for i, s in enumerate(m.sig * np.sqrt(252))} | {f"reste_{i + 1}": s for i, s in enumerate(np.diag(m.P))}])
    return J, pd.DataFrame(lignes), pd.DataFrame(ep), par


def etudier_ruptures(r: pd.Series) -> pd.DataFrame:
    x = r.dropna()
    g = x.groupby(x.index.to_period("M"))
    complet = g.size() >= 10
    lignes = []
    for nom, y in {"log-volatilite": np.log(g.std() * np.sqrt(252))[complet], "rendement moyen": g.mean()[complet] * 252}.items():
        f = ruptures(y.to_numpy())
        vus = {k: ruptures(y.to_numpy()[:k]) for k in range(60, len(y) + 1)}
        d = f["dates"][f["lwz"]]
        bornes = [0, *d, len(y)]
        if not d:
            lignes.append({"serie": nom, "mois": len(y), "n_lwz": 0, "n_bic": f["bic"]})
        for i, k in enumerate(d):
            vu = next((m for m, z in vus.items() if m > k and any(abs(q - k) <= 3 for q in z["dates"][z["lwz"]])), None)
            lignes.append({"serie": nom, "mois": len(y), "n_lwz": f["lwz"], "n_bic": f["bic"], "rupture": str(y.index[k]),
                           "moyenne_avant": y.iloc[bornes[i]:k].mean(), "moyenne_apres": y.iloc[k:bornes[i + 2]].mean(),
                           "reperee_fin": str(y.index[vu - 1]) if vu else None, "retard_mois": vu - 1 - k if vu else np.nan})
    return pd.DataFrame(lignes)


def prevoir(r: np.ndarray, E: dict, h: int, annee: int) -> list[pd.DataFrame]:
    an = E["axe"].year.to_numpy()
    test = np.flatnonzero(an == annee)
    n = test[0] - h
    s = pd.Series(r)
    c = s.fillna(0).cumsum()
    v = np.log(s.rolling(h).std().shift(-h) * np.sqrt(252)).to_numpy()
    x = r[1:] * 100
    vol, ar = Markov(2).ajuster(x[:n - 1]), Markov(2, ar=True).ajuster(x[:n - 1])
    F, G = vol.filtre(x)[0], ar.filtre(x)[0]
    p = np.r_[np.nan, F[:, 1]]
    f = np.r_[np.nan, vol.log_volatilite(F, h)]
    H = np.column_stack([np.log(s.rolling(k).std() * np.sqrt(252)) for k in (5, 20, 60)])
    cle = {"horizon": h, "date": E["axe"][test]}
    return [pd.DataFrame({"obs": (c.shift(-h) - c).to_numpy()[test], "ms_ar": ar.rendement(x, G, h)[test - 1] / 100} | cle).assign(cible="rendement"),
            pd.DataFrame({"obs": v[test], "proba": p[test], "ms_volatilite": f[test] + np.nanmean(v[252:n] - f[252:n]),
                          "har_regimes": prevoir_ols(np.column_stack([H, p, H * p[:, None]]), v, n, test)} | cle).assign(cible="volatilite")]


def main() -> None:
    E = s59.entrees()
    axe, an = E["axe"], E["axe"].year.to_numpy()
    r = E["series"]["CC=F"].to_numpy()
    tr = Parallel(n_jobs=7)(delayed(temps_reel)(r, an, K, a) for K in (2, 3) for a in ANNEES)
    K, choix = choisir_k(r, an, tr)
    choix.to_csv(OUT / "v2_phase3_choix.csv", index=False)
    J, ident, ep, par = identifier(axe, r, tr, K)
    J.to_parquet(PROC / "v2_phase3_regimes.parquet")
    ident.to_csv(OUT / "v2_phase3_identification.csv", index=False)
    ep.to_csv(OUT / "v2_phase3_episodes.csv", index=False)
    par.to_csv(OUT / "v2_phase3_parametres.csv", index=False)
    R = etudier_ruptures(E["series"]["CC=F"])
    R.to_csv(OUT / "v2_phase3_ruptures.csv", index=False)

    P2 = pd.read_parquet(PROC / "v2_phase2_predictions.parquet")
    tout = []
    for nom, serie in E["series"].items():
        res = Parallel(n_jobs=7)(delayed(prevoir)(serie.to_numpy(), E, h, a) for h in HORIZONS for a in ANNEES)
        N = pd.concat([z for x in res for z in x], ignore_index=True).assign(serie=nom)
        z = P2[P2["serie"] == nom].merge(N.rename(columns={"obs": "obs3"}), on=["serie", "cible", "horizon", "date"], how="left")
        assert (z["obs"] - z["obs3"]).abs().max() < 1e-9 and z["obs3"].notna().all()
        z["melange"] = (1 - z["proba"]) * z["har"] + z["proba"] * z["har_rv_x"]
        tout.append(z.drop(columns="obs3"))
    T = pd.concat(tout, ignore_index=True)
    T.to_parquet(PROC / "v2_phase3_predictions.parquet", index=False)
    P = T[T["serie"] == "CC=F"].reset_index(drop=True)
    anciens, s59.MODELES = s59.MODELES, MODELES
    D, Dn = s59.decider(P), s59.decider(T[T["serie"] == "negociable"].reset_index(drop=True))
    D.to_csv(OUT / "v2_phase3_decisions.csv", index=False)
    Dn.to_csv(OUT / "v2_phase3_robustesse.csv", index=False)

    M, Q = [], []
    P["agite"] = J["temps_reel"].reindex(P["date"]).to_numpy()
    for (cible, h), g in P.groupby(["cible", "horizon"]):
        noms = MODELES[cible] + anciens[cible] + BENCH[cible] + ["lasso_ols"]
        for m in noms:
            e = (g["obs"] - g[m]) ** 2
            for per in s59.PERIODES:
                i = s59.periode(g, per).index
                M.append({"cible": cible, "horizon": h, "modele": m, "periode": per, "rmse": np.sqrt(e.loc[i].mean())})
            for per in ("developpement", "finale"):
                x = s59.periode(g, per)
                for etat, w in x.groupby("agite"):
                    Q.append({"cible": cible, "horizon": h, "modele": m, "periode": per, "regime": "agite" if etat else "calme",
                              "n": len(w), "rmse": np.sqrt(e.loc[w.index].mean())})
    M, Q = pd.DataFrame(M), pd.DataFrame(Q)
    M.to_csv(OUT / "v2_phase3_metriques.csv", index=False)
    Q.to_csv(OUT / "v2_phase3_par_regime.csv", index=False)
    pd.set_option("display.width", 250)
    for t in (choix, par, ident, ep, R, D, Dn):
        print(t.round(4).to_string(), "\n")
    print(M.pivot_table(index=["cible", "horizon", "modele"], columns="periode", values="rmse").round(3).to_string())
    print(Q[Q["cible"] == "volatilite"].pivot_table(index=["horizon", "modele"], columns=["periode", "regime"], values="rmse").round(3).to_string())
    print(Q[(Q.cible == "volatilite") & (Q.modele == "har")][["horizon", "periode", "regime", "n"]].to_string())


if __name__ == "__main__":
    main()
