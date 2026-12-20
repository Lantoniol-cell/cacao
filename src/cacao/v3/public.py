"""Serie publique CC=F (Yahoo) pour le moteur du site, sans donnee Bloomberg.

Reprend moteur.donnees.serie("public") du cacao-risk-engine, avec une seule difference :
les sauts d'echeance sont reperes par la regle mecanique du Projet CACAO (scripts/03 et cacao.grille.jours_de_saut)
appliquee aux prix courants, ce qui permet de suivre les seances posterieures au jeu de donnees d'etude.
Regle : jour de volume >= 1000 precede de 3 seances sous 100 contrats ; on marque, de ce jour et du suivant,
celui dont le rendement absolu est le plus grand.
"""
import numpy as np
import pandas as pd

from cacao.v3.variables import _barres
from cacao.v3.config import PRIX_LIVE

FAIBLE, FORT, FENETRE = 100, 1000, 3


def passages(cc: pd.DataFrame) -> pd.DatetimeIndex:
    faible = cc["Volume"] < FAIBLE
    avant = faible.shift(1).rolling(FENETRE).sum() == FENETRE
    return cc.index[avant & (cc["Volume"] >= FORT)]


def sauts(cc: pd.DataFrame) -> pd.Series:
    r = np.log(cc["Close"]).diff().abs()
    m = pd.Series(False, index=cc.index)
    for d in passages(cc):
        i = cc.index.get_loc(d)
        m.loc[r.iloc[i:i + 2].idxmax()] = True
    return m


def prix_publics(fichier=PRIX_LIVE) -> pd.DataFrame:
    cc = pd.read_parquet(fichier).sort_index()
    return cc[cc["Close"].notna() & (cc["Close"] > 0)]


def serie_publique(cc: pd.DataFrame | None = None) -> pd.DataFrame:
    cc = prix_publics() if cc is None else cc
    d = pd.DataFrame(index=cc.index)
    d["prix"] = cc["Close"]
    d["r"] = np.log(cc["Close"]).diff()
    plat = cc["High"] == cc["Low"]
    d["pk"], d["xh"], d["xl"] = _barres(cc["Close"], cc["High"], cc["Low"])
    d.loc[plat, ["pk", "xh", "xl"]] = np.nan
    s = sauts(cc)
    d["saut"] = s
    d["rv_ok"] = d["r"].notna() & ~s
    d.loc[s, "r"] = np.nan
    return d
