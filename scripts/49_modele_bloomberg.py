"""Point 15.1 du protocole : classeur Excel pret a remplir sur le terminal Bloomberg de l'ecole.

Le quota Bloomberg (compte non Bloomberg Anywhere) est limite : chaque formule consomme
des donnees a chaque calcul. Le classeur ne contient donc AUCUNE formule active a
l'ouverture. Les formules sont ecrites en texte (cellules jaunes, sans le signe =) :
l'utilisatrice les active une par une, puis colle le resultat en valeurs.

Deux versions de chaque formule : Excel en francais (separateur ;) et en anglais (,).
Fill=B : un jour sans donnee reste vide, rien n'est recopie ni invente.

Sortie : data/raw/bloomberg/modele_extraction_bloomberg.xlsx (hors depot : donnees sous licence)
Usage : .venv/Scripts/python.exe scripts/49_modele_bloomberg.py
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
SORTIE = ROOT / "data/raw/bloomberg/modele_extraction_bloomberg.xlsx"

JAUNE = PatternFill("solid", fgColor="FFF2CC")
VERT = PatternFill("solid", fgColor="E2EFDA")
GRIS = PatternFill("solid", fgColor="F2F2F2")
GRAS = Font(bold=True)
TITRE = Font(bold=True, size=14)

CHAMPS_P1 = "PX_LAST,OPEN_INT,PX_VOLUME,FUT_CUR_GEN_TICKER"
CHAMPS_P3 = "PX_OPEN,PX_HIGH,PX_LOW"
DEBUT = "DATE(2005,1,1)"


def deux_versions(corps_en: str) -> tuple[str, str]:
    """Formule sans '=' : version francaise (;) et anglaise (,). Les virgules entre guillemets restent."""
    fr, dedans = [], False
    for c in corps_en:
        if c == '"':
            dedans = not dedans
        fr.append(";" if (c == "," and not dedans) else c)
    return "".join(fr), corps_en


def formule(ws, ligne: int, libelle: str, corps_en: str, cible: str) -> None:
    fr, en = deux_versions(corps_en)
    ws.cell(ligne, 1, libelle).font = GRAS
    ws.cell(ligne + 1, 1, "Excel en français :")
    c = ws.cell(ligne + 1, 2, fr)
    c.fill = JAUNE
    ws.cell(ligne + 2, 1, "Excel en anglais :")
    c = ws.cell(ligne + 2, 2, en)
    c.fill = JAUNE
    ws.cell(ligne + 3, 1, f"À coller dans la cellule {cible} (taper = puis Ctrl+V, puis Entrée)").font = Font(italic=True)


def entete(ws, titre: str, ticker: str, remarque: str) -> None:
    ws["A1"] = titre
    ws["A1"].font = TITRE
    ws["A2"] = "Ticker"
    ws["A2"].font = GRAS
    ws["B2"] = ticker
    ws["B2"].fill = VERT
    ws["C2"] = remarque
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 16
    for col in "CDEFGHIJK":
        ws.column_dimensions[col].width = 16


def feuille_future(wb, nom: str, ticker: str, remarque: str) -> None:
    ws = wb.create_sheet(nom)
    entete(ws, f"{nom} : historique quotidien depuis 2005", ticker, remarque)
    formule(ws, 4, "Priorité 1 (sortie en A11)",
            f'BDH(B2,"{CHAMPS_P1}",{DEBUT},"","Days=T","Fill=B")', "A11")
    fr, en = deux_versions(f'BDH(B2,"{CHAMPS_P3}",{DEBUT},"","Days=T","Fill=B")')
    ws["H3"] = "Priorité 3, seulement s'il reste du quota (sortie en H11)"
    ws["H3"].font = GRAS
    ws["H4"], ws["H5"] = "Excel en français :", fr
    ws["H6"], ws["H7"] = "Excel en anglais :", en
    ws["H5"].fill = JAUNE
    ws["H7"].fill = JAUNE
    for j, t in enumerate(["Date", "PX_LAST", "OPEN_INT", "PX_VOLUME", "FUT_CUR_GEN_TICKER"]):
        c = ws.cell(10, 1 + j, t)
        c.font = GRAS
        c.fill = GRIS
    for j, t in enumerate(["Date", "PX_OPEN", "PX_HIGH", "PX_LOW"]):
        c = ws.cell(10, 8 + j, t)
        c.font = GRAS
        c.fill = GRIS


def main() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Mode d'emploi"
    ws.column_dimensions["A"].width = 120
    lignes = [
        ("Extraction Bloomberg du projet cacao (protocole, point 15.1)", TITRE),
        ("", None),
        ("POURQUOI AUCUNE FORMULE N'EST ACTIVE", GRAS),
        ("Chaque formule Bloomberg consomme du quota à chaque calcul. Les formules sont donc écrites en texte dans les cellules jaunes, sans le signe =.", None),
        ("Rien ne part vers Bloomberg tant que tu n'actives pas une formule toi-même.", None),
        ("", None),
        ("COMMENT ACTIVER UNE FORMULE", GRAS),
        ("1. Choisis la cellule jaune qui correspond à la langue d'Excel : français si les formules s'écrivent avec des ; (point-virgule), anglais si c'est avec des ,", None),
        ("2. Clique sur la cellule jaune, Ctrl+C.", None),
        ("3. Clique sur la cellule de sortie indiquée (par exemple A11), tape le signe = puis Ctrl+V, puis Entrée.", None),
        ("4. Attends que les données s'affichent complètement (plusieurs secondes pour 20 ans).", None),
        ("5. TOUT DE SUITE : sélectionne les colonnes remplies, Ctrl+C, puis clic droit > Collage spécial > Valeurs. La formule disparaît, plus de quota consommé.", None),
        ("6. Enregistre (Ctrl+S) après chaque feuille.", None),
        ("", None),
        ("RÈGLES", GRAS),
        ("• Ne jamais cliquer sur Refresh, ne jamais tirer une formule vers le bas (sauf dans les feuilles Contrats, voir les consignes).", None),
        ("• Vérifier le ticker (cellule verte B2) AVANT d'activer la formule : le modifier après relance la requête.", None),
        ("• Si une cellule affiche #N/A Review ou un message de limite : arrête, enregistre ce qui est déjà en valeurs.", None),
        ("• Si FUT_CUR_GEN_TICKER donne une erreur en historique : enlève-le de la formule (garde PX_LAST,OPEN_INT,PX_VOLUME) et continue.", None),
        ("• Fill=B : un jour sans donnée reste vide. Rien n'est recopié ni inventé.", None),
        ("", None),
        ("ORDRE CONSEILLÉ (coche dans la feuille Suivi)", GRAS),
        ("0_Test → NY_CC1 → NY_CC2 à NY_CC6 → vérifier le ticker de Londres → LDN_1 à LDN_6 → GBPUSD → Contrats_NY → Contrats_LDN → priorité 3 si quota restant.", None),
        ("", None),
        ("APRÈS", GRAS),
        ("Enregistre en .xlsx (pas de formules restantes), envoie-toi le fichier. Il sera rangé dans data/raw/bloomberg/ : données sous licence, jamais publiées sur GitHub.", None),
    ]
    for i, (t, f) in enumerate(lignes, 1):
        c = ws.cell(i, 1, t)
        c.alignment = Alignment(wrap_text=True)
        if f:
            c.font = f

    # Test
    ws = wb.create_sheet("0_Test")
    entete(ws, "0_Test : vérifier que l'accès marche (très peu de quota)", "CC1 Comdty", "")
    formule(ws, 4, "Étape A : un seul prix (sortie en A20)", 'BDP(B2,"PX_LAST")', "A20")
    formule(ws, 9, "Étape B : janvier 2024 seulement (sortie en D20)",
            f'BDH(B2,"{CHAMPS_P1}",DATE(2024,1,2),DATE(2024,1,31),"Days=T","Fill=B")', "D20")
    ws["A14"] = "Si l'étape A affiche #N/A Review : toujours bloquée, ne pas continuer."
    ws["A15"] = "Si l'étape B affiche une erreur pour FUT_CUR_GEN_TICKER : retirer ce champ des formules des feuilles NY et LDN."
    ws["A14"].font = ws["A15"].font = Font(italic=True, color="C00000")

    for k in range(1, 7):
        feuille_future(wb, f"NY_CC{k}", f"CC{k} Comdty", "Cacao New York, générique n° %d ($/t)" % k)
    for k in range(1, 7):
        feuille_future(wb, f"LDN_{k}", f"QC{k} Comdty",
                       "Cacao Londres (£/t) : TICKER À VÉRIFIER sur le terminal (recherche « london cocoa ») et corriger avant d'activer")

    ws = wb.create_sheet("GBPUSD")
    entete(ws, "GBPUSD : conversion de Londres en dollars", "GBPUSD Curncy", "")
    formule(ws, 4, "Priorité 1 (sortie en A11)", f'BDH(B2,"PX_LAST",{DEBUT},"","Days=T","Fill=B")', "A11")
    for j, t in enumerate(["Date", "PX_LAST"]):
        c = ws.cell(10, 1 + j, t)
        c.font = GRAS
        c.fill = GRIS

    for nom, ticker in (("Contrats_NY", "CC1 Comdty"), ("Contrats_LDN", "QC1 Comdty")):
        ws = wb.create_sheet(nom)
        entete(ws, f"{nom} : liste des contrats (expirés compris) et leurs dates", ticker,
               "Pour Londres : même ticker que celui vérifié dans LDN_1")
        formule(ws, 4, "Étape 1 : liste des contrats (sortie en A12), puis coller en valeurs",
                'BDS(B2,"FUT_CHAIN","INCLUDE_EXPIRED_CONTRACTS=Y")', "A12")
        ws["A9"] = ("Étape 2 : en B12 tape =BDP(A12;\"FUT_NOTICE_FIRST\") et en C12 =BDP(A12;\"LAST_TRADEABLE_DT\") "
                    "(virgules si Excel en anglais), tire ces deux formules jusqu'au dernier contrat, puis colle en valeurs.")
        ws["A9"].font = GRAS
        ws["A10"] = "Alternative sans formule : sur le terminal, CC1 Comdty CT <GO> affiche les contrats et leurs dates, exportables vers Excel."
        for j, t in enumerate(["Contrat", "FUT_NOTICE_FIRST", "LAST_TRADEABLE_DT"]):
            c = ws.cell(11, 1 + j, t)
            c.font = GRAS
            c.fill = GRIS

    ws = wb.create_sheet("Suivi")
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 60
    for j, t in enumerate(["Feuille", "Fait (oui/non)", "Remarque (erreur, ticker corrigé, date de fin…)"]):
        c = ws.cell(1, 1 + j, t)
        c.font = GRAS
        c.fill = GRIS
    for i, nom in enumerate(["0_Test"] + [f"NY_CC{k}" for k in range(1, 7)] + [f"LDN_{k}" for k in range(1, 7)]
                            + ["GBPUSD", "Contrats_NY", "Contrats_LDN", "Priorité 3 (H11 des feuilles NY et LDN)"], 2):
        ws.cell(i, 1, nom)

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    wb.save(SORTIE)
    print(f"Écrit : {SORTIE}")


if __name__ == "__main__":
    main()
