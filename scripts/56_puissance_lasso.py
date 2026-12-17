"""Point 20 du protocole : quelle taille de signal LASSO + OLS peut-il detecter ? (cibles simulees, vraies variables)

Sortie : outputs/metriques/lasso_puissance.csv
Usage : PYTHONPATH=src .venv/Scripts/python.exe -u scripts/56_puissance_lasso.py
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from cacao.lasso import GRAINE, Pli, candidates

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("groupes", Path(__file__).with_name("55_stabilite_groupes.py"))
gr = importlib.util.module_from_spec(_s)
_s.loader.exec_module(gr)
R2, HORIZONS, TIRAGES = (.01, .02, .05, .10, .20), (5, 20, 60), 200


def tirages(A, an, h, g, graines):
    n = np.flatnonzero(an == 2022)[0] - h
    test = np.flatnonzero(an >= 2022)
    pli, res = Pli(A[:n], h), []
    Z = np.vstack([pli.p.appliquer(A)])
    for s in graines:
        rng = np.random.default_rng([GRAINE, h, s])
        j = rng.integers(Z.shape[1])
        e = np.convolve(rng.normal(size=len(Z) + h - 1), np.ones(h) / np.sqrt(h), "valid")
        for r2 in R2:
            y = np.sqrt(r2) * Z[:, j] + np.sqrt(1 - r2) * e
            f = pli.ajuster(y[:n])
            q = pli.prevoir(f, A[test])[1]
            gain = 1 - ((y[test] - q) ** 2).mean() / ((y[test] - y[:n].mean()) ** 2).mean()
            res.append({"horizon": h, "r2_vrai": r2, "tirage": s, "trouvee": j in f["sel"],
                        "groupe_trouve": g[pli.p.cols[j]] in g[f["cols"]], "n_retenues": len(f["sel"]), "gain": gain})
    return res


def principal():
    d = pd.read_parquet(ROOT / "data/processed/dataset_quotidien.parquet")
    X, _ = candidates(d)
    g, an = gr.groupes(X, .7), d.index.year.to_numpy()
    r = Parallel(n_jobs=7)(delayed(tirages)(X.to_numpy(float), an, h, g, b) for h in HORIZONS for b in np.array_split(range(TIRAGES), 7))
    T = pd.DataFrame([x for l in r for x in l])
    S = T.groupby(["horizon", "r2_vrai"]).agg(tirages=("gain", "size"), trouvee=("trouvee", "mean"), groupe_trouve=("groupe_trouve", "mean"),
                                              n_retenues=("n_retenues", "mean"), gain_median=("gain", "median"), gain_positif=("gain", lambda x: (x > 0).mean())).reset_index()
    S.to_csv(ROOT / "outputs/metriques/lasso_puissance.csv", index=False)
    print(S.round(3).to_string(index=False))


if __name__ == "__main__":
    principal()
