"""Actualisation de la V3 du site, a lancer AVANT le rendu Quarto (appelee par 40_actualiser_marche.py).

Etapes :
  1. prevision  : prevision probabiliste a 1, 5 et 20 seances depuis la derniere cloture CC=F, ajoutee au registre
                  prospectif (ajout seul) ; sautee si les cours ont plus de FRAICHEUR_MAX_JOURS jours ou si une
                  prevision existe deja pour cette seance (l'heure d'emission d'origine est conservee) ;
  2. registres  : registre V3 et registres des laboratoires classes (prospective / horizon entame / retrospective) et evalues ;
  3. synthese   : donnees agregees des laboratoires (inventaire des tests, P7, ICCO, ECA, Londres-New York) ;
  4. publication: fichiers .js lus par les pages, et copie publiee du registre.
Aucune prevision n'est emise pendant le rendu Quarto : un nouveau rendu ne peut pas creer de seconde emission.

Usage : .venv/Scripts/python.exe scripts/41_actualiser_v3.py [--sans-prevision]
Journal : data/live/v3/actualisation.log. Code de sortie non nul en cas d'echec.
"""
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from cacao.v3 import prevision, publication, registres, synthese  # noqa: E402
from cacao.v3.config import FRAICHEUR_MAX_JOURS, PRIX_LIVE, REGISTRE, SORTIE  # noqa: E402

LOG = SORTIE / "actualisation.log"


def journal(msg: str) -> None:
    ligne = f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ} {msg}"
    print(ligne, flush=True)
    SORTIE.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(ligne + "\n")


def faut_il_prevoir(maintenant: datetime) -> tuple[bool, str]:
    derniere = pd.Timestamp(pd.read_parquet(PRIX_LIVE).index.max()).normalize()
    age = (pd.Timestamp(maintenant.date()) - derniere).days
    if age > FRAICHEUR_MAX_JOURS:
        return False, f"cours du {derniere.date()} trop anciens ({age} jours > {FRAICHEUR_MAX_JOURS}) : aucune prevision, les pages signalent l'anciennete"
    if REGISTRE.exists() and (pd.read_csv(REGISTRE)["date_reference"].astype(str) == str(derniere.date())).any():
        courante = SORTIE / "prevision_courante.json"
        if courante.exists() and json.loads(courante.read_text(encoding="utf-8"))["date_reference"] == str(derniere.date()):
            return False, f"prevision deja emise pour la seance du {derniere.date()} : conservee avec son heure d'emission d'origine"
    return True, f"derniere seance {derniere.date()} ({age} jour(s))"


def main() -> None:
    journal("debut de l'actualisation V3")
    try:
        if "--sans-prevision" in sys.argv:
            journal("prevision : non demandee")
        else:
            oui, motif = faut_il_prevoir(datetime.now(timezone.utc))
            journal("prevision : " + motif)
            if oui:
                o = prevision.prevoir()
                journal(f"prevision emise : reference {o['date_reference']}, {o['statut_emission']}")
        registres.main()
        journal("registres evalues")
        synthese.main()
        journal("synthese des laboratoires ecrite")
        publication.main()
        journal("fin : donnees du site a jour")
    except Exception:
        journal("ERREUR :\n" + traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()
