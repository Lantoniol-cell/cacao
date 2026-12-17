"""V2, phase 7 (protocole, point 27) : series publiables du site, toutes fondees sur CC=F.

Sorties : outputs/metriques/v2_site_{trajectoires,futur,intervalles,volatilite,regimes}.csv
Usage : PYTHONPATH=src .venv/Scripts/python.exe scripts/64_donnees_site.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from cacao.lasso import Pli, candidates
from cacao.series import intervalles

ROOT = Path(__file__).resolve().parents[1]
OUT, PROC = ROOT / "outputs/metriques", ROOT / "data/processed"
HORIZONS, PAS = (5, 20, 60, 120), 5  # une seance sur cinq dans les graphiques


def winkler(o, bas, haut, niveau):
    a = 1 - niveau / 100
    return ((haut - bas) + 2 / a * np.maximum(bas - o, 0) + 2 / a * np.maximum(o - haut, 0)).mean()


def main() -> None:
    d = pd.read_parquet(PROC / "dataset_quotidien.parquet")
    axe, prix = d.index, d["cacao_close"]
    X, _ = candidates(d)
    A = X.to_numpy(float)
    L = pd.read_parquet(OUT / "lasso_predictions.parquet")
    traj, futur, couv = [], [], []
    for h in HORIZONS:
        g = L[L["horizon"] == h]
        r = g[g["cible"] == "rendement"].sort_values("date").set_index("date")
        v = g[g["cible"] == "volatilite"].sort_values("date").set_index("date")["har"].reindex(r.index)
        ech = np.exp(v) * np.sqrt(h / 252)
        zero = np.zeros(len(r))
        u = intervalles(r.index, (r["obs"] / ech).to_numpy(), zero, h)
        B = u.mul(ech, axis=0)
        ancien = intervalles(r.index, r["obs"].to_numpy(), zero, h)
        for nom, b in {"liee a la volatilite prevue": B, "erreurs passees": ancien}.items():
            for per, (a1, a2) in {"2013-2021": (2013, 2021), "2022-2026": (2022, 2026), "2024-2026": (2024, 2026)}.items():
                k = (r.index.year >= a1) & (r.index.year <= a2) & r["obs"].notna().to_numpy()
                o = r["obs"].to_numpy()[k]
                couv.append({"horizon": h, "methode": nom, "periode": per, "n": int(k.sum())}
                            | {f"couverture{n}": ((o >= b[f"bas{n}"].to_numpy()[k]) & (o <= b[f"haut{n}"].to_numpy()[k])).mean() for n in (80, 95)}
                            | {f"winkler{n}": winkler(o, b[f"bas{n}"].to_numpy()[k], b[f"haut{n}"].to_numpy()[k], n) for n in (80, 95)})
        # Ajustement sur tout l'echantillon : jamais une prevision.
        y = (np.log(prix).shift(-h) - np.log(prix)).to_numpy()
        ok = np.flatnonzero(np.isfinite(y))
        pli = Pli(A[ok], h)
        ajuste = pd.Series(pli.prevoir(pli.ajuster(y[ok]), A)[1], index=axe)
        p0 = prix.reindex(r.index)
        pos = axe.get_indexer(r.index)
        T = pd.DataFrame({"horizon": h, "origine": r.index, "prix_origine": p0.to_numpy(), "prevision": (p0 * np.exp(r["ols"])).to_numpy(),
                          "ajuste": (p0 * np.exp(ajuste.reindex(r.index))).to_numpy()}
                         | {c: (p0 * np.exp(B[c])).to_numpy() for c in B})
        T["cible"] = [axe[i + h] if i + h < len(axe) else pd.NaT for i in pos]
        connu = T[T["cible"].notna()]
        traj.append(connu.iloc[::-PAS].iloc[::-1])
        z = T.iloc[-1].drop(["cible", "ajuste"]).to_dict()
        z["cible"] = pd.bdate_range(axe[-1], periods=h + 1)[-1]  # date indicative, jours feries ignores
        futur.append(z)
        r2 = 1 - ((y[ok] - ajuste.to_numpy()[ok]) ** 2).sum() / ((y[ok] - y[ok].mean()) ** 2).sum()
        print(h, "R2 ajuste apres coup", round(r2, 3))
    pd.concat(traj).round(1).to_csv(OUT / "v2_site_trajectoires.csv", index=False)
    pd.DataFrame(futur).round(1).to_csv(OUT / "v2_site_futur.csv", index=False)
    C = pd.DataFrame(couv)
    C.to_csv(OUT / "v2_site_intervalles.csv", index=False)

    v = L[(L["cible"] == "volatilite") & (L["horizon"] == 20)].sort_values("date")
    V = pd.DataFrame({"origine": v["date"], "realisee": np.exp(v["obs"]), "har": np.exp(v["har"]), "lasso_ols": np.exp(v["ols"])})
    V.iloc[::-PAS].iloc[::-1].round(4).to_csv(OUT / "v2_site_volatilite.csv", index=False)
    J = pd.read_parquet(PROC / "v2_phase3_regimes.parquet")
    J.iloc[::-PAS].iloc[::-1][["proba_temps_reel", "proba_apres_coup", "regle_simple"]].round(4).rename_axis("date").to_csv(OUT / "v2_site_regimes.csv")
    pd.set_option("display.width", 220)
    print(C.round(3).to_string(), "\n", pd.DataFrame(futur).round(0).T.to_string())


if __name__ == "__main__":
    main()
