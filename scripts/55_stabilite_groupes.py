"""Point 20 du protocole : frequence de selection par groupe de variables correlees (exploratoire).

Entree : data/processed/dataset_quotidien.parquet
Sorties : outputs/metriques/lasso_groupes.csv (composition) et lasso_groupes_stabilite.csv
Usage : PYTHONPATH=src .venv/Scripts/python.exe -u scripts/55_stabilite_groupes.py
"""
import importlib.util
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from cacao.lasso import GRAINE, Pli, candidates

_s = importlib.util.spec_from_file_location("lasso_ols", Path(__file__).with_name("54_lasso_ols.py"))
base = importlib.util.module_from_spec(_s)
_s.loader.exec_module(base)
SEUILS, FENETRES = (0.7, 0.5), ("croissante", "glissante")


def groupes(X: pd.DataFrame, seuil: float) -> np.ndarray:
    C = X.corr(min_periods=252).abs().fillna(0).to_numpy(copy=True)
    D = (1 - (C + C.T) / 2).clip(0, 1)
    np.fill_diagonal(D, 0)
    return fcluster(linkage(squareform(D, checks=False), "complete"), 1 - seuil, "distance")


def selections(A, annees, annee, h, Y, placebo, fenetre):
    n = np.flatnonzero(annees == annee)[0] - h
    a = max(0, n - base.FENETRE_GLISSANTE) if fenetre == "glissante" else 0
    pli, res = Pli(A[a:n], h), []
    cand = np.zeros(A.shape[1], bool)
    cand[pli.p.cols] = True
    for cible, y in Y.items():
        m = np.zeros((1 + len(placebo), A.shape[1]), bool)  # ligne 0 : vraie cible
        for j, v in enumerate([y] + [base.decaler(y, k) for k in placebo]):
            m[j, pli.ajuster(v[a:n])["cols"]] = True
        res.append((fenetre, cible, h, annee, cand, m))
    return res


def principal():
    d = pd.read_parquet(base.ROOT / "data/processed/dataset_quotidien.parquet")
    X, fiche = candidates(d)
    A, annees, noms = X.to_numpy(float), d.index.year.to_numpy(), np.array(X.columns)
    placebo = np.random.default_rng(GRAINE).integers(base.DECALAGE_MIN, len(d) - 120 - base.DECALAGE_MIN, base.N_PLACEBO)
    Y = base.cibles(d)
    res = Parallel(n_jobs=7, verbose=5)(
        delayed(selections)(A, annees, a, h, {c: y.to_numpy() for (c, k), y in Y.items() if k == h}, placebo, f)
        for h in base.H_R for a in reversed(base.ANNEES) for f in FENETRES)
    res = [x for r in res for x in r]

    compo, lignes = [], []
    for seuil in SEUILS:
        g = groupes(X, seuil)
        compo.append(pd.DataFrame({"seuil": seuil, "groupe": g, "variable": noms, "famille": fiche["famille"].to_numpy()}))
        G = np.stack([g == k for k in np.unique(g)]).astype(int)  # groupes x variables
        for f in FENETRES:
            for c, h in Y:
                r = [x for x in res if x[:3] == (f, c, h)]
                possible = np.stack([G @ x[4].astype(int) > 0 for x in r])                   # annees x groupes
                retenu = np.stack([x[5].astype(int) @ G.T > 0 for x in r])                   # annees x tirages x groupes
                n = possible.sum(axis=0)
                with np.errstate(invalid="ignore", divide="ignore"):
                    fr = retenu.sum(axis=0) / n
                vrai = np.stack([x[5][0] for x in r])                                        # annees x variables
                for i, k in enumerate(np.unique(g)):
                    if n[i] < 8:
                        continue
                    membres = np.flatnonzero(G[i])
                    par_var = vrai[:, membres].sum(axis=0)
                    lignes.append({"seuil": seuil, "fenetre": f, "cible": c, "horizon": h, "groupe": k, "taille": len(membres),
                                   "annees_possibles": n[i], "annees_retenu": int(retenu[:, 0, i].sum()), "frequence": fr[0, i],
                                   "seuil_bruit": np.percentile(fr[1:, i], 95), "membres_retenus": int((par_var > 0).sum()),
                                   "membre_principal": noms[membres[par_var.argmax()]], "frequence_max_membre": par_var.max() / n[i]})
    pd.concat(compo).to_csv(base.OUT / "lasso_groupes.csv", index=False)
    T = pd.DataFrame(lignes)
    T["stable_fenetre"] = (T.frequence >= .8) & (T.frequence > T.seuil_bruit)
    T["stable"] = T.groupby(["seuil", "cible", "horizon", "groupe"])["stable_fenetre"].transform(lambda s: len(s) == 2 and s.all())
    T.to_csv(base.OUT / "lasso_groupes_stabilite.csv", index=False)
    print("fini")


if __name__ == "__main__":
    principal()
