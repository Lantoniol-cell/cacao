"""Copie en lecture seule les resultats des laboratoires declares dans config/labos.json vers data/labos/.

Les projets des laboratoires ne sont jamais modifies : on lit leurs fichiers de resultats et on ecrit
uniquement dans data/labos/ (hors Git : certains fichiers contiennent des previsions datees calculees sur
la serie negociable Bloomberg, qui ne doivent pas etre publiees ; le site n'en publie que des agregats).
Un fichier absent est signale et laisse tel quel dans data/labos/ (la copie precedente reste utilisee).
Journal : data/live/v3/copie_labos.csv (date, fichier, empreinte).

Usage : .venv/Scripts/python.exe scripts/42_copier_labos.py
"""
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from cacao.v3.config import CONFIG_LABOS, LABOS, SORTIE  # noqa: E402


def main() -> int:
    cfg = json.loads(CONFIG_LABOS.read_text(encoding="utf-8"))
    LABOS.mkdir(parents=True, exist_ok=True)
    SORTIE.mkdir(parents=True, exist_ok=True)
    quand = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lignes, manquants = [], 0
    for lab in cfg["labos"]:
        base = (RACINE / lab["dossier"] / lab["resultats"]).resolve()
        cibles = [(f, lab["prefixe"] + f) for f in lab["fichiers"]] + [(f, f) for f in lab.get("sans_prefixe", [])]
        for src, dst in cibles:
            s = base / src
            if not s.exists():
                manquants += 1
                print(f"ABSENT : {s} (copie precedente conservee)")
                continue
            shutil.copy2(s, LABOS / dst)
            lignes.append(f"{quand},{dst},{hashlib.sha256(s.read_bytes()).hexdigest()[:16]}")
    j = SORTIE / "copie_labos.csv"
    with j.open("a", encoding="utf-8") as f:
        if j.stat().st_size == 0:
            f.write("copie_utc,fichier,empreinte\n")
        f.write("\n".join(lignes) + "\n")
    print(f"{len(lignes)} fichiers copies, {manquants} absents")
    return manquants


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
