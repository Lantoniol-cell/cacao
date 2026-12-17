"""Prevision mensuelle a partir de fondamentaux dates par leur publication (protocole, point 25)."""
import numpy as np
import pandas as pd

MINI = 36


def simple(x: np.ndarray, y: np.ndarray, x0: float) -> float:
    """Regression a une variable ; nan si la variable manque ou si l'historique est trop court."""
    ok = np.isfinite(x) & np.isfinite(y)
    if not np.isfinite(x0) or ok.sum() < MINI or x[ok].std() == 0:
        return np.nan
    b = np.cov(x[ok], y[ok])[0, 1] / x[ok].var(ddof=1)
    return float(y[ok].mean() + b * (x0 - x[ok].mean()))


def ecart_valeur(prix: np.ndarray, ratio: np.ndarray, t: int) -> np.ndarray:
    """Residus, pour les mois 0 a t, de log(prix) sur log(ratio) estimee sur ces seuls mois."""
    p, q = np.log(prix[:t + 1]), np.log(ratio[:t + 1])
    ok = np.isfinite(p) & np.isfinite(q)
    if ok.sum() < MINI:
        return np.full(t + 1, np.nan)
    b, a = np.polyfit(q[ok], p[ok], 1)
    return p - a - b * q


def prevoir(d: pd.DataFrame, r: pd.Series, h: int, debut: str = "2012-01-01") -> pd.DataFrame:
    """d : une ligne par fin de mois (prix, ratio, solde, pluie, oni, pente). r : rendement log du mois."""
    c = r.cumsum()
    y = (c.shift(-h) - c).to_numpy()
    prix, ratio = d["prix"].to_numpy(), d["ratio"].to_numpy()
    lignes = []
    for t in np.flatnonzero(d.index >= debut):
        n = t - h + 1  # dernier mois d'entrainement : t-h, dont la cible est connue en t
        yy = y[:n]
        moyenne = yy[np.isfinite(yy)].mean()
        ecart = ecart_valeur(prix, ratio, t)
        f = {k: simple(d[k].to_numpy()[:n], yy, d[k].iloc[t]) for k in ("solde", "pluie", "oni", "pente")}
        f["ecart_valeur"] = simple(ecart[:n], yy, ecart[t])
        manque = [k for k, v in f.items() if not np.isfinite(v)]
        f = {k: v if np.isfinite(v) else moyenne for k, v in f.items()}
        lignes.append({"date": d.index[t], "obs": y[t], "marche_aleatoire": 0.0, "moyenne": moyenne, **f,
                       "combinaison": np.mean(list(f.values())), "manquantes": len(manque)})
    return pd.DataFrame(lignes)
