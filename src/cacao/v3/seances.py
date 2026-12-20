"""Calendrier approximatif des seances du cacao ICE US (New York).

Sert uniquement a deux choses : estimer la date d'echeance affichee (marquee "estimee") et decider si une
prevision est emise avant l'ouverture de la premiere seance de son horizon. L'echeance reelle, utilisee pour
l'evaluation, est toujours la h-ieme seance presente dans les donnees de prix.
Jours feries retenus : ceux des bourses americaines (Nouvel An, Martin Luther King, Presidents' Day, Vendredi saint,
Memorial Day, Juneteenth, 4 juillet, Labor Day, Thanksgiving, Noel). Ouverture du cacao : 4 h 45, heure de New York.
"""
from datetime import datetime, time, timezone

import pandas as pd
from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr,
                                    USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday)
from pandas.tseries.offsets import CustomBusinessDay


class CalendrierICE(AbstractHolidayCalendar):
    rules = [Holiday("Nouvel An", month=1, day=1, observance=nearest_workday), USMartinLutherKingJr, USPresidentsDay, GoodFriday,
             USMemorialDay, Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
             Holiday("Independance", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay,
             Holiday("Noel", month=12, day=25, observance=nearest_workday)]


JOUR = CustomBusinessDay(calendar=CalendrierICE())
OUVERTURE_NY = time(4, 45)


def seance_n(ref, n: int) -> pd.Timestamp:
    return pd.Timestamp(ref) + n * JOUR


def ouverture_premiere_seance(ref) -> datetime:
    j = seance_n(ref, 1)
    t = pd.Timestamp.combine(j.date(), OUVERTURE_NY).tz_localize("America/New_York")
    return t.tz_convert("UTC").to_pydatetime().astimezone(timezone.utc)
