"""Chemins et constantes de la V3 du site (previsions probabilistes, suivi prospectif, laboratoire).

Tout ce que la V3 ecrit est dans data/live/v3/ (hors de docs/, hors de Git) ; le site en lit des copies.
Les resultats des laboratoires sont copies en lecture dans data/labos/ par scripts/42_copier_labos.py.
"""
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
PRIX_LIVE = RACINE / "data/live/cc_f.parquet"     # cours publics CC=F, mis a jour par la tache nocturne
LABOS = RACINE / "data/labos"                      # copies en lecture des resultats des laboratoires
SORTIE = RACINE / "data/live/v3"                   # sorties de la V3 (prevision courante, syntheses, journal)
REGISTRE = SORTIE / "registre_v3.csv"              # registre prospectif : ajout seul, jamais reecrit
DONNEES_SITE = RACINE / "site_v2/v3/donnees"       # fichiers .js lus par les pages (generes, hors Git)
CONFIG_LABOS = RACINE / "config/labos.json"        # liste declarative des laboratoires
VERSION_MODELE = "HAR-public-FHS 1.0"   # moteur du cacao-risk-engine (protocole 1e26ebcc..., amendements A1-A2)
HORIZONS = (1, 5, 20)
FRAICHEUR_MAX_JOURS = 4  # au-dela, le site signale des donnees anciennes et n'emet pas de prevision
MIN_EVALUATIONS = 30     # en dessous, le tableau des performances affiche "echantillon insuffisant"
