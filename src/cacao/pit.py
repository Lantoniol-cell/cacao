"""Donnees datees deux fois : jour observe et jour ou la valeur est devenue publique.

Une table « point-in-time » a quatre colonnes : serie, observe_le, disponible_le, valeur. La meme
observation peut apparaitre plusieurs fois, une par edition (ICCO). Une seance ne voit que ce qui a
ete publie strictement avant elle.
"""
from pathlib import Path

import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from pandas.tseries.offsets import CustomBusinessDay

RETARDS_CFTC = Path(__file__).resolve().parents[2] / "config/cftc_publications_retardees.csv"
COLONNES = ["serie", "observe_le", "disponible_le", "valeur"]


def publication_cftc(rapports: pd.DatetimeIndex, retards: bool = True) -> pd.DatetimeIndex:
    """Date de publication : 3e jour ouvre federal apres le rapport, sauf retard officiel connu."""
    ouvre = CustomBusinessDay(3, calendar=USFederalHolidayCalendar())
    dates = pd.Series([d + ouvre for d in rapports], index=rapports)
    if retards:
        connus = pd.read_csv(RETARDS_CFTC, parse_dates=["date_rapport", "publie_le"]).set_index("date_rapport")["publie_le"]
        dates.update(connus)
    return pd.DatetimeIndex(dates)


def table(valeurs: pd.Series, disponible_le, serie: str) -> pd.DataFrame:
    """Met une serie indexee par date d'observation au format point-in-time."""
    t = pd.DataFrame({"serie": serie, "observe_le": valeurs.index, "disponible_le": pd.DatetimeIndex(disponible_le),
                      "valeur": valeurs.to_numpy(dtype=float)}).dropna(subset=["valeur"])
    if (t["disponible_le"] < t["observe_le"]).any():
        raise ValueError(f"{serie} : valeur disponible avant d'etre observee")
    return t


def vue(t: pd.DataFrame, seance) -> pd.Series:
    """Ce qu'on savait avant la seance : derniere observation publiee, dans sa derniere edition."""
    x = t[t["disponible_le"] < pd.Timestamp(seance)].sort_values(["observe_le", "disponible_le"])
    return x.groupby("serie")["valeur"].last()


def aligner(t: pd.DataFrame, axe: pd.DatetimeIndex, tolerance_jours: int) -> pd.DataFrame:
    """Equivalent de `vue` pour toutes les seances. Une valeur trop ancienne reste vide."""
    res = {}
    for nom, x in t.groupby("serie"):
        x = x.sort_values(["disponible_le", "observe_le"])
        x = x[x["observe_le"] >= x["observe_le"].cummax()]  # une revision du passe ne cache pas le recent
        f = pd.merge_asof(pd.DataFrame({"date": axe}).astype("datetime64[ns]"),
                          x[["disponible_le", "valeur"]].astype({"disponible_le": "datetime64[ns]"}),
                          left_on="date", right_on="disponible_le", direction="backward",
                          allow_exact_matches=False, tolerance=pd.Timedelta(days=tolerance_jours))
        res[nom] = f["valeur"].to_numpy()
    return pd.DataFrame(res, index=axe)
