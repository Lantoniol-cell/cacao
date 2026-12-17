"""Modeles autoregressifs et de volatilite de la phase 2 (protocole, point 22).

Convention : une prevision faite a la cloture t ne lit que des lignes <= t. L'entrainement d'un pli
s'arrete h seances avant le test, pour que toutes ses cibles soient connues.
"""
import warnings

import numpy as np
import pandas as pd
from arch import arch_model
from scipy import stats
from sklearn.model_selection import TimeSeriesSplit

from cacao.lasso import ols

RETARDS = (1, 2, 5, 10, 20)
LN2 = np.log(2)


def retards(r: np.ndarray, p: int) -> np.ndarray:
    """Colonnes r(t), r(t-1), ..., r(t-p+1)."""
    return np.column_stack([pd.Series(r).shift(k).to_numpy() for k in range(p)])


def prevoir_ols(X: np.ndarray, y: np.ndarray, n: int, test: np.ndarray) -> np.ndarray:
    g = np.isfinite(X[:n]).all(axis=1) & np.isfinite(y[:n])
    b = ols(X[:n][g], y[:n][g])
    return b[0] + X[test] @ b[1:]


def choisir_p(r: np.ndarray, y: np.ndarray, n: int, h: int, X: np.ndarray | None = None) -> int:
    """Nombre de retards par validation chronologique interne a l'entrainement."""
    err = []
    for p in RETARDS:
        Z = retards(r, p) if X is None else np.column_stack([retards(r, p), X])
        g = np.flatnonzero(np.isfinite(Z[:n]).all(axis=1) & np.isfinite(y[:n]))
        err.append(np.mean([np.mean((y[g[b]] - prevoir_lignes(Z, y, g[a], g[b])) ** 2)
                            for a, b in TimeSeriesSplit(5, gap=h).split(g)]))
    return RETARDS[int(np.argmin(err))]


def prevoir_lignes(Z, y, a, b):
    c = ols(Z[a], y[a])
    return c[0] + Z[b] @ c[1:]


def parkinson(haut: pd.Series, bas: pd.Series) -> pd.Series:
    """Variance quotidienne tiree de la fourchette ; une fourchette nulle n'informe pas."""
    v = np.log(haut / bas) ** 2 / (4 * LN2)
    return v.where(v > 0)


def har_rv(v: pd.Series) -> np.ndarray:
    """Log-volatilite annualisee moyenne sur 1, 5 et 22 seances."""
    return np.column_stack([np.log(np.sqrt(v.rolling(k, min_periods=max(1, int(.7 * k))).mean() * 252)).ffill(limit=10)
                            for k in (1, 5, 22)])


def variance_garch(r: np.ndarray, n: int, h: int, modele: str) -> np.ndarray:
    """Log-volatilite annualisee prevue sur h seances, a chaque date, avec des parametres appris sur r[:n].

    r en pourcentage, sans valeur manquante. Seule la date t et le passe entrent dans la valeur en t.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = arch_model(r[:n], mean="Constant", vol="EGARCH" if modele == "egarch" else "GARCH", p=1, o=int(modele == "egarch"),
                       q=1, dist="t", rescale=False).fit(disp="off", options={"maxiter": 2000})
    if f.convergence_flag != 0:
        raise RuntimeError(f"{modele} : pas de convergence (n={n})")
    q = f.params
    e, w, a, b = r - q["mu"], q["omega"], q["alpha[1]"], q["beta[1]"]
    s = np.empty(len(r) + 1)  # s[t+1] : variance (ou son log) de la seance t+1, connue en t
    k = np.arange(h)
    if modele == "egarch":
        g = q["gamma[1]"]
        s[0] = np.log(np.var(r[:n]))
        for t in range(len(r)):
            z = e[t] / np.exp(s[t] / 2)
            s[t + 1] = w + a * (abs(z) - np.sqrt(2 / np.pi)) + g * z + b * s[t]
        # L'ecart entre E|z| de la Student et celui de la normale ajoute une derive au log.
        nu = q["nu"]
        abs_t = np.sqrt((nu - 2) / np.pi) * np.exp(_lg((nu - 1) / 2) - _lg(nu / 2))
        derive = w + a * (abs_t - np.sqrt(2 / np.pi))
        var = np.exp(s[1:, None] * b ** k + derive * _cumul(b, h)).mean(axis=1)
    else:
        s[0] = np.var(r[:n])
        for t in range(len(r)):
            s[t + 1] = w + a * e[t] ** 2 + b * s[t]
        var = (s[1:, None] * (a + b) ** k + w * _cumul(a + b, h)).mean(axis=1)
    return np.log(np.sqrt(var * 252) / 100)


def _cumul(b: float, h: int) -> np.ndarray:
    """0, 1, 1 + b, 1 + b + b^2, ... : exact aussi quand b vaut 1."""
    return np.r_[0.0, np.cumsum(b ** np.arange(h - 1))]


def _lg(x):
    from scipy.special import gammaln
    return gammaln(x)


def diebold_mariano(gain: np.ndarray, h: int) -> tuple[float, float]:
    """Statistique et p unilaterale (gain moyen > 0), correction de petit echantillon HLN."""
    g = np.asarray(gain, float)
    n, d = len(g), g - g.mean()
    lrv = d @ d / n + 2 * sum((1 - l / h) * (d[l:] @ d[:-l]) / n for l in range(1, h))
    stat = g.mean() / np.sqrt(lrv / n) * np.sqrt(max((n + 1 - 2 * h + h * (h - 1) / n) / n, 0))
    return float(stat), float(stats.t.sf(stat, n - 1))


def intervalles(dates: pd.DatetimeIndex, obs: np.ndarray, pred: np.ndarray, h: int, niveaux=(80, 95), ans: int = 3) -> pd.DataFrame:
    """Bornes tirees des seules erreurs deja connues au debut de chaque annee de test."""
    e, an = obs - pred, dates.year.to_numpy()
    res = {f"{c}{n}": np.full(len(obs), np.nan) for n in niveaux for c in ("bas", "haut")}
    for a in np.unique(an)[ans:]:
        test = np.flatnonzero(an == a)
        passe = e[:max(test[0] - h, 0)]
        passe = passe[np.isfinite(passe)]
        for n in niveaux:
            q = np.percentile(passe, [(100 - n) / 2, (100 + n) / 2])
            res[f"bas{n}"][test], res[f"haut{n}"][test] = pred[test] + q[0], pred[test] + q[1]
    return pd.DataFrame(res, index=dates)
