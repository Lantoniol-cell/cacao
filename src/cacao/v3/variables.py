"""Series quotidiennes du moteur (protocole, section 1).

Version du site : seule la serie publique CC=F est utilisee (cacao.v3.public) ; la serie negociable Bloomberg
du cacao-risk-engine n'est pas reprise ici.
Colonnes : r (log-rendement), pk (variance de Parkinson du jour, NaN si inutilisable), xh, xl (excursions
ln(H/C), ln(L/C) du jour), rv_ok (rendement utilisable pour la volatilite passee).
"""
import numpy as np
import pandas as pd

LN2 = np.log(2)


def _barres(c, h, l):
    ok = h.notna() & l.notna() & (h > l) & (h >= c) & (l <= c)
    pk = (np.log(h / l) ** 2 / (4 * LN2)).where(ok)
    return pk, np.log(h / c).where(ok), np.log(l / c).where(ok)


def variables(d: pd.DataFrame) -> pd.DataFrame:
    """Variables du HAR, connues a la cloture t. Cibles futures notees f_*."""
    r = d["r"].where(d["rv_ok"])
    r2 = r ** 2
    X = pd.DataFrame(index=d.index)
    for k in (5, 20, 60):
        X[f"lrv{k}"] = 0.5 * np.log(r2.rolling(k, min_periods=int(.8 * k)).mean() * 252)
    pk = d["pk"]
    X["lpk1"] = 0.5 * np.log(pk * 252)
    X["lpk1"] = X["lpk1"].fillna(X["lrv5"])  # barre inutilisable : volatilite close-a-close sur 5 seances
    for k in (5, 20):
        X[f"lpk{k}"] = 0.5 * np.log(pk.rolling(k, min_periods=int(.6 * k)).mean() * 252)
    cum = d["r"].fillna(0).cumsum()
    for h in (1, 5, 20):
        X[f"y{h}"] = cum.shift(-h) - cum
        X[f"f_lrv{h}"] = 0.5 * np.log(d["r"].pow(2).rolling(h).mean().shift(-h) * 252) if h > 1 else np.nan
    X["f_lpk1"] = X["lpk1"].shift(-1).where(pk.shift(-1).notna())
    # excursions futures pour les franchissements (relatives a la cloture t)
    X["cum"] = cum
    X["hc"], X["lc"] = d["xh"], d["xl"]
    return X


def plis(index, ok, h, annees=range(2012, 2027)):
    an = index.year
    pos = np.arange(len(index))
    for a in annees:
        te = np.flatnonzero((an == a) & ok)
        if not len(te):
            continue
        debut = np.flatnonzero(an == a)[0]
        tr = np.flatnonzero(ok & (pos + h <= debut))
        yield a, tr, te
