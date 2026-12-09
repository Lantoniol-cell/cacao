"""Collecte du COT d'ICE Futures Europe (point 15.1 du protocole) : positions sur le cacao de Londres.

Source : fichiers annuels publics https://www.ice.com/publicdocs/futures/COTHist{annee}.csv
- Les fichiers bruts sont gardés tels quels dans data/raw/t4_investisseurs/ice_europe_cot/.
- Seules les lignes du cacao de Londres sont extraites dans ice_europe_cot_cacao.csv.
- Aucune valeur n'est imputée : les cellules '#VALUE!' ou vides deviennent NaN.
"""
from __future__ import annotations

import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "data" / "raw" / "t4_investisseurs" / "ice_europe_cot"
URL = "https://www.ice.com/publicdocs/futures/COTHist{annee}.csv"
ENTETE = {"User-Agent": "Mozilla/5.0 (projet etudiant cacao)"}


def telecharger(annee: int) -> Path | None:
    cible = DOSSIER / f"COTHist{annee}.csv"
    r = requests.get(URL.format(annee=annee), headers=ENTETE, timeout=120)
    # Certains fichiers (2023, 2026) commencent par une marque d'ordre d'octets UTF-8.
    if r.status_code != 200 or not r.content.removeprefix(b"\xef\xbb\xbf").startswith(b"Market_and_Exchange_Names"):
        print(f"{annee} : indisponible (HTTP {r.status_code})")
        return None
    cible.write_bytes(r.content)
    print(f"{annee} : {len(r.content):,} octets")
    return cible


def lire(chemin: Path) -> pd.DataFrame:
    brut = chemin.read_bytes()
    encodage = "utf-8-sig" if brut.startswith(b"\xef\xbb\xbf") else "latin-1"
    df = pd.read_csv(chemin, dtype=str, encoding=encodage)
    # Les en-têtes varient selon les années (ex. 'Swap__Positions_Short_All') : on les normalise.
    df.columns = [c.strip().replace("__", "_") for c in df.columns]
    df["fichier"] = chemin.name
    return df


def main() -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    fichiers = []
    for annee in range(2005, date.today().year + 1):
        f = telecharger(annee)
        if f is not None:
            fichiers.append(f)
        time.sleep(1)

    tout = pd.concat([lire(f) for f in fichiers], ignore_index=True)
    noms = tout["Market_and_Exchange_Names"].str.strip()
    print("\nMarchés contenant 'cocoa' :")
    print(noms[noms.str.contains("cocoa", case=False)].value_counts().to_string())

    cacao = tout[noms.str.contains("cocoa", case=False)].copy()
    cacao["date_positions"] = pd.to_datetime(cacao["As_of_Date_Form_MM/DD/YYYY"].str.strip(), format="%m/%d/%Y")
    num = [c for c in cacao.columns if c not in ("Market_and_Exchange_Names", "As_of_Date_In_Form_YYMMDD",
                                                 "As_of_Date_Form_MM/DD/YYYY", "Contract_Units",
                                                 "FutOnly_or_Combined", "fichier", "date_positions")
           and not c.startswith("CFTC_")]
    for c in num:
        cacao[c] = pd.to_numeric(cacao[c].str.strip().replace({"#VALUE!": None, "": None}), errors="coerce")
    avant = len(cacao)
    cacao = cacao.drop_duplicates(subset=["Market_and_Exchange_Names", "date_positions", "FutOnly_or_Combined"],
                                  keep="last").sort_values(["FutOnly_or_Combined", "date_positions"])
    print(f"\nLignes cacao : {avant}, après dédoublonnage : {len(cacao)}")
    cacao.to_csv(DOSSIER / "ice_europe_cot_cacao.csv", index=False)
    print(f"Écrit : {DOSSIER / 'ice_europe_cot_cacao.csv'}")


if __name__ == "__main__":
    main()
