"""Etudes d'evenements par comparaison a des dates ordinaires (protocole, point 24)."""
import numpy as np
import pandas as pd


def seance_zero(axe: pd.DatetimeIndex, date, apres_cloture: bool = False) -> int:
    """Premiere seance ou l'information peut entrer dans le prix."""
    return int(axe.searchsorted(pd.Timestamp(date), side="right" if apres_cloture else "left"))


def reaction(r: pd.Series, fin: int) -> pd.Series:
    """Rendement cumule de 0 a `fin`, centre sur 250 seances et reduit sur 60, toutes finissant a -6."""
    c = r.cumsum()
    cumul = c.shift(-fin) - c.shift(1)
    k = fin + 1
    return (cumul - k * r.rolling(250).mean().shift(6)) / (r.rolling(60).std().shift(6) * np.sqrt(k))


def rapport_volatilite(r: pd.Series) -> pd.Series:
    """Log du rapport entre la volatilite des seances +2 a +21 et celle des seances -25 a -6."""
    s = np.log(r.rolling(20).std())
    return s.shift(-21) - s.shift(6)


def ordinaires(n: int, evenements, marge: int = 5) -> np.ndarray:
    libre = np.ones(n, bool)
    for i in evenements:
        libre[max(0, i - marge):i + marge + 1] = False
    return libre


def p_placebo(valeur: float, reference: np.ndarray) -> float:
    x = np.abs(reference[np.isfinite(reference)])
    return float((1 + (x >= abs(valeur)).sum()) / (1 + len(x)))


def p_moyenne_absolue(valeurs: np.ndarray, reference: np.ndarray, tirages: int = 10000, graine: int = 42) -> float:
    """Part des tirages de dates ordinaires dont la reaction absolue moyenne atteint celle observee."""
    x = np.abs(reference[np.isfinite(reference)])
    a = np.random.default_rng(graine)
    m = np.array([a.choice(x, len(valeurs), replace=False).mean() for _ in range(tirages)])
    return float((1 + (m >= np.abs(valeurs).mean()).sum()) / (1 + tirages))


def spearman_permutation(x: np.ndarray, y: np.ndarray, tirages: int = 10000, graine: int = 42) -> tuple[float, float]:
    a, b = pd.Series(x).rank().to_numpy(), pd.Series(y).rank().to_numpy()
    a, b = (a - a.mean()) / a.std(), (b - b.mean()) / b.std()
    rho = float((a * b).mean())
    g = np.random.default_rng(graine)
    s = np.array([(a * g.permutation(b)).mean() for _ in range(tirages)])
    return rho, float((1 + (np.abs(s) >= abs(rho) - 1e-12).sum()) / (1 + tirages))
