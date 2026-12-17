"""V2, phase 5 (protocole, point 25) : fondamentaux a 3, 6 et 12 mois, et revisions de l'ICCO.

Sorties : outputs/metriques/v2_phase5_{decisions,robustesse,metriques,revisions}.csv
          data/processed/v2_phase5_{mensuel,predictions}.parquet (hors depot)
Usage : PYTHONPATH=src .venv/Scripts/python.exe scripts/62_phase5_fondamentaux.py
"""
import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from cacao.evenements import spearman_permutation
from cacao.fondamentaux import prevoir
from cacao.lasso import holm, p_bootstrap
from cacao.pit import aligner

ROOT = Path(__file__).resolve().parents[1]
OUT, PROC = ROOT / "outputs/metriques", ROOT / "data/processed"
sys.path.insert(0, str(ROOT / "scripts"))
MODELES, BENCH = ["solde", "ecart_valeur", "pente", "combinaison"], ["marche_aleatoire", "moyenne"]


def entrees() -> tuple[pd.DataFrame, dict, pd.Series]:
    d = pd.read_parquet(PROC / "dataset_quotidien.parquet")
    n = pd.read_parquet(PROC / "bbg_serie_negociable.parquet").query("bourse == 'ny'")
    neg = np.log1p(n["rendement"]).dropna()
    neg = neg[neg.index <= d.index[-1]]
    axe = neg.index
    fins = pd.DatetimeIndex(pd.Series(axe, index=axe).groupby(axe.to_period("M")).last())
    fins = fins[:-1]  # le dernier mois du jeu de donnees n'est pas complet
    pit = pd.read_parquet(PROC / "v2_point_in_time.parquet")
    ic = aligner(pit[pit["serie"].isin(["ICCO_SOLDE", "ICCO_BROYAGES", "ICCO_RATIO"])], axe, 400)
    g = pd.read_parquet(PROC / "bbg_generiques.parquet").query("bourse == 'ny'").pivot_table(index="date", columns="rang", values="PX_LAST")
    q = lambda s: s.reindex(axe, method="ffill", limit=10)
    X = pd.DataFrame({"prix": q(g[1]), "ratio": ic["ICCO_RATIO"], "solde": ic["ICCO_SOLDE"] / ic["ICCO_BROYAGES"] * 100,
                      "pluie": q(d[["CHIRPS_ANOM6M_CIV", "CHIRPS_ANOM6M_GHA"]].mean(axis=1, skipna=False)), "oni": q(d["ONI"]),
                      "pente": q(np.log(g[3] / g[1]))}).loc[fins]
    mois = lambda r: r.cumsum().reindex(axe, method="ffill").loc[fins].diff()
    return X, {"negociable": mois(neg), "CC=F": mois(np.log(d["cacao_close"]).diff().fillna(0))}, neg


def perte(x, m):
    return ((x["obs"] - x[m]) ** 2).to_numpy()


def decider(P: pd.DataFrame) -> pd.DataFrame:
    t = []
    for h, g in P.groupby("horizon"):
        fin, dev = g[g["date"] >= "2022"], g[g["date"] < "2022"]
        dur = min(BENCH, key=lambda m: perte(fin, m).mean())
        ref = perte(fin, dur).mean()
        for m in MODELES:
            e = [p_bootstrap(perte(fin, b) - perte(fin, m), max(6, h)) for b in BENCH]
            _, bas, haut = e[BENCH.index(dur)]
            t.append({"horizon_mois": h, "modele": m, "benchmark_le_plus_dur": dur, "gain_final": 1 - perte(fin, m).mean() / ref,
                      "ic_bas": bas / ref, "ic_haut": haut / ref,
                      "gain_developpement_min": min(1 - perte(dev, m).mean() / perte(dev, b).mean() for b in BENCH),
                      "p": max(x[0] for x in e), "n_developpement": len(dev), "n_final": len(fin), "fenetres_independantes": len(fin) // h})
    t = pd.DataFrame(t)
    t["p_holm"] = holm(t["p"])
    t["performant"] = (t["p_holm"] < .05) & (t["gain_developpement_min"] > 0) & (t["gain_final"] > 0)
    return t


def revisions(neg: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    ic = importlib.import_module("61_phase4_evenements").editions().dropna(subset=["production_1"]).sort_values("date").reset_index(drop=True)
    c, axe = neg.cumsum().to_numpy(), neg.index
    i = axe.searchsorted(ic["date"])
    ic["precedente"] = ic["revision"].shift(1).where(ic["campagne"] == ic["campagne"].shift(1))
    ic["rendement_avant"] = [np.nan] + [c[b - 6] - c[a] if b - 6 > a else np.nan for a, b in zip(i[:-1], i[1:])]
    t = []
    for nom, v in {"revision precedente": "precedente", "rendement entre editions": "rendement_avant"}.items():
        z = ic.dropna(subset=["revision", v])
        rho, p = spearman_permutation(z[v].to_numpy(), z["revision"].to_numpy())
        t.append({"test": nom, "n": len(z), "rho": rho, "p": p})
    t = pd.DataFrame(t)
    t["p_holm"] = holm(t["p"])
    return t, ic


def main() -> None:
    X, R, neg = entrees()
    X.to_parquet(PROC / "v2_phase5_mensuel.parquet")
    tout = [prevoir(X, r, h).assign(serie=nom, horizon=h) for nom, r in R.items() for h in (3, 6, 12)]
    T = pd.concat(tout, ignore_index=True).dropna(subset=["obs"])
    T.to_parquet(PROC / "v2_phase5_predictions.parquet", index=False)
    P = T[T["serie"] == "negociable"]
    D, Dn = decider(P), decider(T[T["serie"] == "CC=F"])
    D.to_csv(OUT / "v2_phase5_decisions.csv", index=False)
    Dn.to_csv(OUT / "v2_phase5_robustesse.csv", index=False)
    M = pd.DataFrame([{"horizon_mois": h, "periode": nom, "modele": m, "n": len(x), "rmse": np.sqrt(perte(x, m).mean()),
                       "gain_vs_marche_aleatoire": 1 - perte(x, m).sum() / perte(x, "marche_aleatoire").sum(),
                       "signes_justes": ((x[m] > 0) == (x["obs"] > 0)).mean(), "toujours_hausse": (x["obs"] > 0).mean()}
                      for h, g in P.groupby("horizon") for nom, x in {"developpement": g[g["date"] < "2022"], "finale": g[g["date"] >= "2022"]}.items()
                      for m in ["moyenne", "solde", "ecart_valeur", "pente", "pluie", "oni", "combinaison"]])
    M.to_csv(OUT / "v2_phase5_metriques.csv", index=False)
    V, ic = revisions(neg)
    V.to_csv(OUT / "v2_phase5_revisions.csv", index=False)
    pd.set_option("display.width", 250)
    print(X.describe().round(3).to_string(), "\nmanquants\n", X.isna().sum().to_dict(), X.index[[0, -1]])
    print(D.round(4).to_string(), "\nCC=F\n", Dn.round(4).to_string(), "\n", V.round(4).to_string())
    print(M.pivot_table(index=["horizon_mois", "modele"], columns="periode", values=["gain_vs_marche_aleatoire", "signes_justes", "toujours_hausse"]).round(3).to_string())
    print("mois avec variable manquante", P.groupby("horizon")["manquantes"].apply(lambda s: (s > 0).sum()).to_dict())


if __name__ == "__main__":
    main()
