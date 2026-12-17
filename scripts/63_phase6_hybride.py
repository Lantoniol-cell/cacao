"""V2, phase 6 (protocole, point 26) : hybrides des modeles existants. Exploratoire.

Entrees : v2_phase3_predictions (script 60), v2_phase5_predictions (script 62)
Sorties : outputs/metriques/v2_phase6_{decisions,robustesse,metriques,poids}.csv
          data/processed/v2_phase6_predictions.parquet (hors depot)
Usage : PYTHONPATH=src .venv/Scripts/python.exe scripts/63_phase6_hybride.py
"""
import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from cacao.hybride import combiner

ROOT = Path(__file__).resolve().parents[1]
OUT, PROC = ROOT / "outputs/metriques", ROOT / "data/processed"
sys.path.insert(0, str(ROOT / "scripts"))
s59 = importlib.import_module("59_phase2_ar_volatilite")
HYBRIDES = ["moyenne_simple", "erreur_inverse", "poids_optimaux"]
MEMBRES = {"rendement": ["marche_aleatoire", "moyenne", "ar", "arx", "lasso_ols", "ms_ar"],
           "volatilite": ["moyenne", "volatilite_passee", "har", "har_rv", "har_rv_x", "garch", "egarch", "lasso_ols", "ms_volatilite", "har_regimes"]}
PERIODES = {"developpement": (2013, 2021), "finale": (2022, 2026), "2016-2017": (2016, 2017), "2020-2021": (2020, 2021), "2023-2025": (2023, 2025)}


def main() -> None:
    axe = pd.read_parquet(PROC / "dataset_quotidien.parquet", columns=["cacao_close"]).index
    P = pd.read_parquet(PROC / "v2_phase3_predictions.parquet")
    F = pd.read_parquet(PROC / "v2_phase5_predictions.parquet", columns=["serie", "horizon", "date", "combinaison"])
    tout, poids = [], []
    for (serie, cible, h), g in P.groupby(["serie", "cible", "horizon"]):
        membres = list(MEMBRES[cible])
        if cible == "rendement" and h in (60, 120):
            f = F[(F["serie"] == serie) & (F["horizon"] == {60: 3, 120: 6}[h])].set_index("date")["combinaison"]
            g = g.assign(fondamentaux=f.reindex(pd.DatetimeIndex(g["date"]), method="ffill", tolerance=pd.Timedelta(days=45)).to_numpy())
            membres.append("fondamentaux")
        c, w = combiner(g, membres, h, axe)
        tout.append(c)
        poids.append(w.assign(serie=serie, cible=cible, horizon=h))
    T, W = pd.concat(tout, ignore_index=True), pd.concat(poids, ignore_index=True)
    assert T[HYBRIDES].notna().all().all()
    T.to_parquet(PROC / "v2_phase6_predictions.parquet", index=False)
    W[W["serie"] == "CC=F"].drop(columns="serie").to_csv(OUT / "v2_phase6_poids.csv", index=False)
    s59.MODELES = {k: HYBRIDES for k in MEMBRES}
    D = s59.decider(T[T["serie"] == "CC=F"].reset_index(drop=True))
    N = s59.decider(T[T["serie"] == "negociable"].reset_index(drop=True))
    D.to_csv(OUT / "v2_phase6_decisions.csv", index=False)
    N.to_csv(OUT / "v2_phase6_robustesse.csv", index=False)
    M = []
    for (cible, h), g in T[T["serie"] == "CC=F"].groupby(["cible", "horizon"]):
        ref = "marche_aleatoire" if cible == "rendement" else "har"
        for per, (a, b) in PERIODES.items():
            x = g[g["date"].dt.year.between(a, b)]
            for m in HYBRIDES + MEMBRES[cible] + (["fondamentaux"] if cible == "rendement" and h >= 60 else []):
                if len(x) and x[m].notna().all():
                    M.append({"cible": cible, "horizon": h, "periode": per, "modele": m, "n": len(x), "rmse": np.sqrt(s59.perte(x, m).mean()),
                              "gain_vs_reference": 1 - s59.perte(x, m).sum() / s59.perte(x, ref).sum()})
    M = pd.DataFrame(M)
    M.to_csv(OUT / "v2_phase6_metriques.csv", index=False)
    pd.set_option("display.width", 250)
    print(D.round(4).to_string(), "\nnegociable\n", N.round(4).to_string())
    print(M.pivot_table(index=["cible", "horizon", "modele"], columns="periode", values="gain_vs_reference").round(3).to_string())
    print(W[(W["serie"] == "CC=F") & (W["hybride"] == "poids_optimaux") & W["annee"].isin([2013, 2018, 2022, 2024, 2026])].drop(columns=["serie", "hybride"]).round(2).to_string())


if __name__ == "__main__":
    main()
