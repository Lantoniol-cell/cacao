"""Point 15.1 du protocole : extraction Bloomberg par l'API du terminal (blpapi), sans Excel.

A lancer UNIQUEMENT sur le poste Bloomberg de l'ecole, terminal ouvert et session connectee.
Le quota du compte est limite : une etape a la fois, en commencant par le test.

Etapes (argument --etape) :
  test      : un prix (BDP) puis CC1 en janvier 2024, pour verifier l'acces et les champs
  ny        : CC1 a CC6 Comdty depuis 2005 (priorite 1)
  ldn       : generiques de Londres 1 a 6 (ticker a confirmer, --racine-londres, defaut QC)
  gbp       : GBPUSD Curncy, cloture
  contrats  : liste des contrats (expires compris) et leurs dates, New York et Londres
  p3        : ouverture, plus haut, plus bas, CC1 a CC6 et Londres (seulement s'il reste du quota)

Regles :
- aucun jour n'est rempli : nonTradingDayFillOption = ACTIVE_DAYS_ONLY, rien n'est invente ;
- un fichier deja present n'est pas retelecharge (economie de quota) ;
- a la premiere erreur de limite ou de droits, le script s'arrete et le signale ;
- sorties dans data/raw/bloomberg/ (hors depot : donnees sous licence).

Usage : python scripts/50_extraire_bloomberg.py --etape test
Prerequis : paquet blpapi (pip install blpapi --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/)
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

try:
    import blpapi
except ImportError:
    sys.exit("blpapi absent : demander a l'utilisatrice avant toute installation.")

ROOT = Path(__file__).resolve().parents[1]
SORTIE = ROOT / "data/raw/bloomberg"
DEBUT = "20050101"
CHAMPS_P1 = ["PX_LAST", "OPEN_INT", "PX_VOLUME", "FUT_CUR_GEN_TICKER"]
CHAMPS_P3 = ["PX_OPEN", "PX_HIGH", "PX_LOW"]
MOTS_ARRET = ("LIMIT", "REVIEW", "NOT_AUTHORIZED", "NO_AUTH", "DAILY_CAPACITY", "MONTHLY")


class Arret(Exception):
    """Erreur de limite ou de droits : on s'arrete sans insister."""


def session() -> blpapi.Session:
    opts = blpapi.SessionOptions()
    opts.setServerHost("localhost")
    opts.setServerPort(8194)
    s = blpapi.Session(opts)
    if not s.start():
        sys.exit("Connexion impossible : le terminal Bloomberg est-il ouvert et connecte ?")
    if not s.openService("//blp/refdata"):
        sys.exit("Service //blp/refdata indisponible.")
    return s


def verifier_erreur(texte: str) -> None:
    if any(m in texte.upper() for m in MOTS_ARRET):
        raise Arret(texte)


def reponses(s: blpapi.Session):
    """Parcourt les messages jusqu'a la reponse finale."""
    while True:
        ev = s.nextEvent(30000)
        for msg in ev:
            if msg.hasElement("responseError"):
                texte = str(msg.getElement("responseError"))
                verifier_erreur(texte)
                raise RuntimeError(texte)
            yield ev.eventType(), msg
        if ev.eventType() == blpapi.Event.RESPONSE:
            return
        if ev.eventType() == blpapi.Event.TIMEOUT:
            raise RuntimeError("Pas de reponse en 30 s.")


def historique(s, titre: str, champs: list[str], debut: str, fin: str) -> list[dict]:
    req = s.getService("//blp/refdata").createRequest("HistoricalDataRequest")
    req.getElement("securities").appendValue(titre)
    for c in champs:
        req.getElement("fields").appendValue(c)
    req.set("startDate", debut)
    req.set("endDate", fin)
    req.set("periodicitySelection", "DAILY")
    req.set("nonTradingDayFillOption", "ACTIVE_DAYS_ONLY")
    s.sendRequest(req)
    lignes = []
    for _, msg in reponses(s):
        if not msg.hasElement("securityData"):
            continue
        sd = msg.getElement("securityData")
        if sd.hasElement("securityError"):
            texte = str(sd.getElement("securityError"))
            verifier_erreur(texte)
            print(f"  {titre} : erreur de titre {texte}")
        if sd.hasElement("fieldExceptions") and sd.getElement("fieldExceptions").numValues() > 0:
            texte = str(sd.getElement("fieldExceptions"))
            verifier_erreur(texte)
            print(f"  {titre} : champ(s) refuse(s) -> {texte.strip()[:300]}")
        fd = sd.getElement("fieldData")
        for i in range(fd.numValues()):
            p = fd.getValueAsElement(i)
            ligne = {"date": str(p.getElementAsDatetime("date"))}
            for c in champs:
                ligne[c] = p.getElementValue(c) if p.hasElement(c) else ""
            lignes.append(ligne)
    return lignes


def reference(s, titres: list[str], champs: list[str], surcharges: dict | None = None) -> dict:
    req = s.getService("//blp/refdata").createRequest("ReferenceDataRequest")
    for t in titres:
        req.getElement("securities").appendValue(t)
    for c in champs:
        req.getElement("fields").appendValue(c)
    for k, v in (surcharges or {}).items():
        o = req.getElement("overrides").appendElement()
        o.setElement("fieldId", k)
        o.setElement("value", v)
    s.sendRequest(req)
    res = {}
    for _, msg in reponses(s):
        if not msg.hasElement("securityData"):
            continue
        tab = msg.getElement("securityData")
        for i in range(tab.numValues()):
            sd = tab.getValueAsElement(i)
            t = sd.getElementAsString("security")
            if sd.hasElement("securityError"):
                texte = str(sd.getElement("securityError"))
                verifier_erreur(texte)
                print(f"  {t} : erreur {texte.strip()[:200]}")
                continue
            res[t] = sd.getElement("fieldData")
    return res


def ecrire(nom: str, lignes: list[dict]) -> None:
    f = SORTIE / nom
    if not lignes:
        print(f"  {nom} : aucune ligne, fichier non ecrit")
        return
    with f.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)
    print(f"  {nom} : {len(lignes)} lignes, {lignes[0]['date'] if 'date' in lignes[0] else ''} -> "
          f"{lignes[-1]['date'] if 'date' in lignes[-1] else ''}")


def deja(nom: str) -> bool:
    if (SORTIE / nom).exists():
        print(f"  {nom} : deja present, saute (supprimer a la main pour refaire)")
        return True
    return False


def series(s, racine: str, prefixe: str, champs: list[str], suffixe: str) -> None:
    fin = date.today().strftime("%Y%m%d")
    for k in range(1, 7):
        titre = f"{racine}{k} Comdty"
        nom = f"{prefixe}{k}_{suffixe}.csv"
        if not deja(nom):
            ecrire(nom, historique(s, titre, champs, DEBUT, fin))


def contrats(s, generique: str, nom: str) -> None:
    if deja(nom):
        return
    chaine = reference(s, [generique], ["FUT_CHAIN"], {"INCLUDE_EXPIRED_CONTRACTS": "Y"})
    if generique not in chaine:
        print(f"  {generique} : pas de liste de contrats")
        return
    tab = chaine[generique].getElement("FUT_CHAIN")
    liste = [tab.getValueAsElement(i).getElementAsString(tab.getValueAsElement(i).getElement(0).name())
             for i in range(tab.numValues())]
    print(f"  {generique} : {len(liste)} contrats")
    dates = reference(s, liste, ["FUT_NOTICE_FIRST", "LAST_TRADEABLE_DT"])
    lignes = []
    for t in liste:
        fd = dates.get(t)
        lignes.append({"contrat": t,
                       "FUT_NOTICE_FIRST": str(fd.getElementValue("FUT_NOTICE_FIRST")) if fd is not None and fd.hasElement("FUT_NOTICE_FIRST") else "",
                       "LAST_TRADEABLE_DT": str(fd.getElementValue("LAST_TRADEABLE_DT")) if fd is not None and fd.hasElement("LAST_TRADEABLE_DT") else ""})
    ecrire(nom, lignes)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--etape", required=True, choices=["test", "ny", "ldn", "gbp", "contrats", "p3"])
    ap.add_argument("--racine-londres", default="QC", help="racine du generique de Londres, a confirmer sur le terminal")
    a = ap.parse_args()
    SORTIE.mkdir(parents=True, exist_ok=True)
    s = session()
    try:
        if a.etape == "test":
            r = reference(s, ["CC1 Comdty"], ["PX_LAST"])
            print("BDP CC1 :", r["CC1 Comdty"].getElementValue("PX_LAST") if "CC1 Comdty" in r else "rien")
            lignes = historique(s, "CC1 Comdty", CHAMPS_P1, "20240102", "20240131")
            print(f"BDH CC1 janvier 2024 : {len(lignes)} lignes")
            for l in lignes[:3]:
                print("  ", l)
        elif a.etape == "ny":
            series(s, "CC", "ny_cc", CHAMPS_P1, "p1")
        elif a.etape == "ldn":
            series(s, a.racine_londres, f"ldn_{a.racine_londres.lower()}", CHAMPS_P1, "p1")
        elif a.etape == "gbp":
            if not deja("gbpusd.csv"):
                ecrire("gbpusd.csv", historique(s, "GBPUSD Curncy", ["PX_LAST"], DEBUT, date.today().strftime("%Y%m%d")))
        elif a.etape == "contrats":
            contrats(s, "CC1 Comdty", "contrats_ny.csv")
            contrats(s, f"{a.racine_londres}1 Comdty", f"contrats_ldn_{a.racine_londres.lower()}.csv")
        elif a.etape == "p3":
            series(s, "CC", "ny_cc", CHAMPS_P3, "p3")
            series(s, a.racine_londres, f"ldn_{a.racine_londres.lower()}", CHAMPS_P3, "p3")
    except Arret as e:
        print(f"ARRET : limite ou droits Bloomberg atteints. Ne pas relancer. Detail : {str(e)[:300]}")
        sys.exit(2)
    finally:
        s.stop()


if __name__ == "__main__":
    main()
