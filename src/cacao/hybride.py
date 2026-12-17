"""Combinaisons de previsions, poids appris sur les seules erreurs passees (protocole, point 26)."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

HISTORIQUE = 600


def poids_inverse(F: np.ndarray, y: np.ndarray) -> np.ndarray:
    w = 1 / ((F - y[:, None]) ** 2).mean(axis=0)
    return w / w.sum()


def poids_optimaux(F: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Poids positifs de somme 1 qui minimisent l'erreur quadratique."""
    E = F - y[:, None]
    S = E.T @ E / len(y)
    S /= np.trace(S) / len(S)
    k = len(S)
    r = minimize(lambda w: w @ S @ w, np.full(k, 1 / k), jac=lambda w: 2 * S @ w, method="SLSQP", bounds=[(0, 1)] * k,
                 constraints={"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(k)},
                 options={"maxiter": 1000, "ftol": 1e-14})
    if not r.success:
        raise RuntimeError(r.message)
    w = np.clip(r.x, 0, None)
    return w / w.sum()


def combiner(g: pd.DataFrame, membres: list[str], h: int, axe: pd.DatetimeIndex, premiere: int = 2013) -> tuple[pd.DataFrame, pd.DataFrame]:
    """g : previsions d'une cible et d'un horizon (date, obs, membres). Rend les hybrides et les poids annuels."""
    g = g.sort_values("date").reset_index(drop=True)
    position = axe.get_indexer(g["date"])
    an = g["date"].dt.year.to_numpy()
    sorties, poids = [], []
    for a in range(premiere, an.max() + 1):
        test = an == a
        passe = position + h < axe.searchsorted(pd.Timestamp(f"{a}-01-01"))  # cible connue avant l'annee
        ici = [m for m in membres if g.loc[passe, m].notna().sum() >= HISTORIQUE and g.loc[test, m].notna().all()]
        x = g.loc[passe, ["obs", *ici]].dropna()
        F, y, T = x[ici].to_numpy(), x["obs"].to_numpy(), g.loc[test, ici].to_numpy()
        W = {"moyenne_simple": np.full(len(ici), 1 / len(ici)), "erreur_inverse": poids_inverse(F, y), "poids_optimaux": poids_optimaux(F, y)}
        sorties.append(g[test].assign(**{k: T @ w for k, w in W.items()}))
        poids += [{"annee": a, "hybride": k, "n": len(y)} | dict(zip(ici, w)) for k, w in W.items()]
    return pd.concat(sorties), pd.DataFrame(poids)
