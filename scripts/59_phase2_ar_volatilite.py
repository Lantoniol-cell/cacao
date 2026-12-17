"""V2, phase 2 (protocole, point 22) : AR, ARX, HAR-RV, HAR-RV-X, GARCH et EGARCH face aux benchmarks.

Entrees : dataset_quotidien, v2_point_in_time (script 58), bbg_* (script 51), lasso_predictions_complet (script 54)
Sorties : data/processed/v2_phase2_predictions.parquet (hors depot, derive de Bloomberg)
          outputs/metriques/v2_phase2_{decisions,metriques,mcs,couverture,robustesse,retards}.csv
Usage : PYTHONPATH=src .venv/Scripts/python.exe scripts/59_phase2_ar_volatilite.py
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

from pathlib import Path

import numpy as np
import pandas as pd
from arch.bootstrap import MCS
from joblib import Parallel, delayed

from cacao.lasso import GRAINE, holm, ols, p_bootstrap
from cacao.pit import aligner
from cacao.series import (choisir_p, diebold_mariano, har_rv, intervalles, parkinson, prevoir_ols, retards,
                          variance_garch)

ROOT = Path(__file__).resolve().parents[1]
OUT, PROC = ROOT / "outputs/metriques", ROOT / "data/processed"
HORIZONS, ANNEES = (5, 20, 60, 120), range(2010, 2027)
PERIODES = {"developpement": (2010, 2021), "finale": (2022, 2026), "calme": (2010, 2023), "crise": (2024, 2026)}
BENCH = {"rendement": ["marche_aleatoire", "moyenne"], "volatilite": ["moyenne", "volatilite_passee", "har"]}
MODELES = {"rendement": ["ar", "arx"], "volatilite": ["har_rv", "har_rv_x", "garch", "egarch"]}


def entrees() -> dict:
    d = pd.read_parquet(PROC / "dataset_quotidien.parquet")
    axe = d.index
    g = pd.read_parquet(PROC / "bbg_generiques.parquet").query("bourse == 'ny'")
    prix = g.pivot_table(index="date", columns="rang", values="PX_LAST")
    pente = np.log(prix[3] / prix[1]).reindex(axe).ffill(limit=10)
    deux = g[g["rang"] == 2].set_index("date").reindex(axe)
    pit = pd.read_parquet(PROC / "v2_point_in_time.parquet")
    fonds = aligner(pit[pit["serie"] == "CFTC_NET_FONDS"], axe, 60)["CFTC_NET_FONDS"]
    ivol = np.log(pd.read_parquet(PROC / "bbg_marche.parquet")["ivol30_ny"].reindex(axe).ffill(limit=10))
    n = pd.read_parquet(PROC / "bbg_serie_negociable.parquet").query("bourse == 'ny'")
    brut = np.log(d["cacao_close"]).diff()
    neg = np.log1p(n["rendement"]).reindex(axe)
    return {"axe": axe, "series": {"CC=F": brut, "negociable": neg.fillna(0).where(brut.notna())},
            "pente": pente, "fonds": fonds, "dollar": np.log(d["dx_y_nyb"]).diff(20), "ivol": ivol,
            "har_rv": har_rv(parkinson(deux["PX_HIGH"], deux["PX_LOW"]))}


def un_pli(r: np.ndarray, E: dict, h: int, annee: int) -> dict:
    """Une annee de test, un horizon. r : rendements quotidiens, premiere valeur manquante."""
    an = E["axe"].year.to_numpy()
    test = np.flatnonzero(an == annee)
    n = test[0] - h
    s = pd.Series(r)
    c = s.fillna(0).cumsum()
    y = (c.shift(-h) - c).to_numpy()
    v = np.log(s.rolling(h).std().shift(-h) * np.sqrt(252)).to_numpy()
    assert np.isfinite(y[:n]).all()
    X = np.column_stack([E["pente"], E["fonds"], E["dollar"]])
    p1, p2 = choisir_p(r, y, n, h), choisir_p(r, y, n, h, X)
    R = {"obs": y[test], "marche_aleatoire": np.zeros(len(test)), "moyenne": np.full(len(test), y[:n].mean()),
         "ar": prevoir_ols(retards(r, p1), y, n, test), "arx": prevoir_ols(np.column_stack([retards(r, p2), X]), y, n, test)}
    H = np.column_stack([np.log(s.rolling(k).std() * np.sqrt(252)) for k in (5, 20, 60)])
    Z = np.column_stack([E["har_rv"], E["ivol"], E["pente"], s.rolling(20).sum()])
    V = {"obs": v[test], "moyenne": np.full(len(test), np.nanmean(v[:n])),
         "volatilite_passee": np.log(s.rolling(h).std() * np.sqrt(252)).to_numpy()[test], "har": prevoir_ols(H, v, n, test),
         "har_rv": prevoir_ols(E["har_rv"], v, n, test), "har_rv_x": prevoir_ols(Z, v, n, test)}
    trou = ~np.isfinite(V["har_rv_x"])
    V["har_rv_x"] = np.where(trou, V["har_rv"], V["har_rv_x"])
    for m in ("garch", "egarch"):
        f = np.r_[np.nan, variance_garch(r[1:] * 100, n - 1, h, m)]
        V[m] = f[test] + np.nanmean(v[252:n] - f[252:n])
    cle = {"horizon": h, "date": E["axe"][test]}
    return {"pred": [pd.DataFrame(R | cle).assign(cible="rendement"), pd.DataFrame(V | cle).assign(cible="volatilite")],
            "info": {"horizon": h, "annee": annee, "p_ar": p1, "p_arx": p2, "jours_sans_x": int(trou.sum())}}


def perte(x: pd.DataFrame, m: str) -> np.ndarray:
    return ((x["obs"] - x[m]) ** 2).to_numpy()


def periode(g: pd.DataFrame, nom: str) -> pd.DataFrame:
    a, b = PERIODES[nom]
    return g[g["date"].dt.year.between(a, b)]


def decider(P: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for (cible, h), g in P.groupby(["cible", "horizon"]):
        fin, dev = periode(g, "finale"), periode(g, "developpement")
        dur = min(BENCH[cible], key=lambda m: perte(fin, m).mean())
        for m in MODELES[cible]:
            t = [p_bootstrap(perte(fin, b) - perte(fin, m), max(20, h)) for b in BENCH[cible]]
            _, bas, haut = t[BENCH[cible].index(dur)]
            ref = perte(fin, dur).mean()
            lignes.append({"cible": cible, "horizon": h, "modele": m, "benchmark_le_plus_dur": dur,
                           "gain_final": 1 - perte(fin, m).mean() / ref, "ic_bas": bas / ref, "ic_haut": haut / ref,
                           "gain_developpement_min": min(1 - perte(dev, m).mean() / perte(dev, b).mean() for b in BENCH[cible]),
                           "p": max(x[0] for x in t), "p_dm": diebold_mariano(perte(fin, dur) - perte(fin, m), h)[1],
                           "n_final": len(fin), "fenetres_independantes": len(fin) // h})
    t = pd.DataFrame(lignes)
    t["p_holm"] = holm(t["p"])
    t["performant"] = (t["p_holm"] < .05) & (t["gain_developpement_min"] > 0) & (t["gain_final"] > 0)
    return t


def mesurer(P: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    M, C, K = [], [], []
    for (cible, h), g in P.groupby(["cible", "horizon"]):
        noms = MODELES[cible] + BENCH[cible] + ["lasso_ols"]
        for per in PERIODES:
            x = periode(g, per)
            for m in noms:
                l = {"cible": cible, "horizon": h, "periode": per, "modele": m, "n": len(x), "rmse": np.sqrt(perte(x, m).mean()),
                     "mae": (x["obs"] - x[m]).abs().mean()} | {f"r2_vs_{b}": 1 - perte(x, m).sum() / perte(x, b).sum() for b in BENCH[cible]}
                if cible == "rendement" and m != "marche_aleatoire":
                    l |= {"signes_justes": ((x[m] > 0) == (x["obs"] > 0)).mean(), "toujours_hausse": (x["obs"] > 0).mean()}
                M.append(l)
        fin = periode(g, "finale")
        s = MCS(np.column_stack([perte(fin, m) for m in noms]), size=.1, reps=2000, block_size=max(20, h), seed=GRAINE)
        s.compute()
        K += [{"cible": cible, "horizon": h, "modele": noms[i], "p_mcs": v, "retenu": i in s.included} for i, v in s.pvalues["Pvalue"].items()]
        for m in noms:
            b = intervalles(pd.DatetimeIndex(g["date"]), g["obs"].to_numpy(), g[m].to_numpy(), h).set_axis(g.index)
            for per in ("finale", "calme", "crise"):
                x = periode(g, per)
                z = b.loc[x.index].dropna()
                o = x.loc[z.index, "obs"]
                C.append({"cible": cible, "horizon": h, "modele": m, "periode": per, "n": len(z)}
                         | {f"couverture{k}": ((o >= z[f"bas{k}"]) & (o <= z[f"haut{k}"])).mean() for k in (80, 95)}
                         | {f"largeur{k}": (z[f"haut{k}"] - z[f"bas{k}"]).mean() for k in (80, 95)})
    return pd.DataFrame(M), pd.DataFrame(C), pd.DataFrame(K)


def main() -> None:
    E = entrees()
    L = pd.read_parquet(PROC / "lasso_predictions_complet.parquet")
    L = L[L["cible"].isin(BENCH)][["cible", "horizon", "date", "ols", "neg_ols", "obs", "har"]]
    tout = []
    for nom, r in E["series"].items():
        res = Parallel(n_jobs=7)(delayed(un_pli)(r.to_numpy(), E, h, a) for h in HORIZONS for a in ANNEES)
        P = pd.concat([p for x in res for p in x["pred"]], ignore_index=True)
        P = P.merge(L.rename(columns={"ols" if nom == "CC=F" else "neg_ols": "lasso_ols", "obs": "obs19", "har": "har19"}),
                    how="left", on=["cible", "horizon", "date"])
        if nom == "CC=F":  # memes cibles et meme HAR qu'au point 19
            z = P.dropna(subset=["obs"])
            assert np.nanmax((z["obs"] - z["obs19"]).abs()) < 1e-9 and np.nanmax((z["har"] - z["har19"]).abs()) < 1e-9
            pd.DataFrame([x["info"] for x in res]).to_csv(OUT / "v2_phase2_retards.csv", index=False)
        tout.append(P[P["obs"].notna()].assign(serie=nom))
    T = pd.concat(tout, ignore_index=True)
    noms = sorted({m for k in BENCH for m in BENCH[k] + MODELES[k]} | {"lasso_ols"})
    T[["serie", "cible", "horizon", "date", "obs", *noms]].to_parquet(PROC / "v2_phase2_predictions.parquet", index=False)
    P = T[T["serie"] == "CC=F"].reset_index(drop=True)
    D = decider(P)
    D.to_csv(OUT / "v2_phase2_decisions.csv", index=False)
    M, C, K = mesurer(P)
    M.to_csv(OUT / "v2_phase2_metriques.csv", index=False)
    C.to_csv(OUT / "v2_phase2_couverture.csv", index=False)
    K.to_csv(OUT / "v2_phase2_mcs.csv", index=False)
    N = decider(T[T["serie"] == "negociable"].reset_index(drop=True))
    N.to_csv(OUT / "v2_phase2_robustesse.csv", index=False)
    pd.set_option("display.width", 250)
    print(D.round(4).to_string(), "\n\nNegociable\n", N.round(4).to_string())
    print(M[M["periode"] == "finale"].round(4).to_string())
    print(K.pivot_table(index="modele", columns=["cible", "horizon"], values="p_mcs").round(3).to_string())
    print(C[C["periode"] == "finale"].round(3).to_string())


if __name__ == "__main__":
    main()
