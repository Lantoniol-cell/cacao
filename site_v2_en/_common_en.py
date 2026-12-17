"""Version anglaise des elements communs : reprend site/_commun.py et ajoute les libelles anglais.

Les pages anglaises (site_en/*.qmd) lisent exactement les memes fichiers de resultats que les pages
francaises : seuls les textes changent, aucun chiffre n'est recalcule differemment.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site_v2"))

import plotly.io as pio  # noqa: E402

from _commun import *  # noqa: E402,F401,F403
from _commun import FAMILLES  # noqa: E402

# Format anglais des nombres dans les graphiques : point decimal, virgule des milliers.
pio.templates["cacao"].layout.separators = ".,"

FAMILIES = {"climat": "Climate", "geopolitique": "Geopolitics", "biodiversite": "Biodiversity",
            "couts_production": "Production costs", "production_offre": "Production / supply",
            "marche_finance": "Market and finance", "investisseurs_biais": "Investors and biases",
            "demande_substituts": "Demand and substitutes"}
assert list(FAMILIES) == list(FAMILLES)

READING = {"brute": "Raw", "sans_passage": "Control (no roll window)", "sans_sauts": "Control (jump days neutralised)"}
BENCHMARKS = {"persistance": "Persistence", "momentum": "Momentum", "logistique": "Logistic on past price",
              "majorite": "Majority class", "moyenne_passee": "Past average", "marche_aleatoire": "Random walk"}
YES_NO = {True: "Yes", False: "No"}

# Evenements de config/evenements.csv, traduits a partir du texte francais (memes faits, memes sources).
EVENTS = {
    "2011-01-24": ("Alassane Ouattara calls for a one-month suspension of Ivorian cocoa exports during the post-election crisis", "Bloomberg"),
    "2019-07-10": ("Côte d'Ivoire and Ghana impose a living income differential of 400 dollars per tonne for 2020/21",
                   "Bloomberg and The Peninsula citing Reuters"),
    "2024-03-26": ("The cocoa contract exceeds 10,000 dollars per tonne for the first time", "Bloomberg"),
    "2024-09-30": ("Côte d'Ivoire sets its farmgate price above Ghana's for the new harvest", "Bloomberg"),
    "2024-12-18": ("The EU Council adopts the 12-month postponement of the deforestation regulation", "Council of the EU"),
    "2026-02-12": ("Ghana announces an overhaul of its domestic cocoa price, cut to 2,587 cedis per bag according to MyJoyOnline",
                   "Bloomberg and MyJoyOnline"),
}


def events_en(ev):
    """Remplace les colonnes evenement et source par leur traduction ; un evenement non traduit garde le francais."""
    ev = ev.copy()
    cle = ev["date"].dt.strftime("%Y-%m-%d")
    ev["evenement"] = [EVENTS.get(k, (e, s))[0] for k, e, s in zip(cle, ev["evenement"], ev["source"])]
    ev["source"] = [EVENTS.get(k, (e, s))[1] for k, e, s in zip(cle, ev["evenement"], ev["source"])]
    return ev
