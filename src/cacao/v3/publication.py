"""Ecrit les fichiers de donnees lus par les pages V3 dans le navigateur (site_v2/v3/donnees/*.js).

Ces fichiers sont generes avant le rendu Quarto et publies comme ressources du site. Ce qui change chaque
soir (prevision, registre, anciennete des cours) est ainsi lu cote lecteur, independamment du gel des pages.
Aucune serie quotidienne Bloomberg n'y figure : seulement CC=F (Yahoo), les revisions ICCO et des agregats.
"""
import json

import pandas as pd

from cacao.v3.config import DONNEES_SITE, MIN_EVALUATIONS, SORTIE


def ecrire(nom: str, var: str, obj) -> None:
    DONNEES_SITE.mkdir(parents=True, exist_ok=True)
    (DONNEES_SITE / nom).write_text(f"window.{var} = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


def main() -> None:
    P = json.loads((SORTIE / "prevision_courante.json").read_text(encoding="utf-8"))
    D = json.loads((SORTIE / "site_donnees.json").read_text(encoding="utf-8"))
    R = pd.read_csv(SORTIE / "registre_evalue.csv")
    ecrire("donnees_prevision.js", "V3P", P)
    ecrire("donnees_risque.js", "V3D", {k: D[k] for k in ("p7", "extremes", "icco", "eca", "londres", "moteur")})
    ecrire("donnees_labo.js", "V3D", {k: D[k] for k in ("inventaire", "comparaisons", "chiffres")})
    ecrire("donnees_suivi.js", "V3S", {"registre": json.loads(R[R.registre == "V3 (site)"].to_json(orient="records")), "min_evaluations": MIN_EVALUATIONS})
    # le registre complet est publie tel quel : l'historique Git du site date chaque ligne de facon independante
    (DONNEES_SITE / "registre_v3.csv").write_bytes((SORTIE / "registre_v3.csv").read_bytes())
    print(f"donnees du site ecrites dans {DONNEES_SITE}")


if __name__ == "__main__":
    main()
