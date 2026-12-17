"""Collecte deux fondamentaux dates : bilans mondiaux ICCO et broyages europeens ECA.

ICCO : chaque communique trimestriel resume production, broyages, solde, stocks et ratio
stocks/broyages, tels que publies ce jour-la. On obtient donc de vraies editions successives,
et non la derniere revision. Les tableaux ont trois colonnes de valeurs, la derniere etant
l'estimation la plus recente de la campagne la plus recente.
ECA : dernier tableau trimestriel (2016 a aujourd'hui), donc valeurs actuelles et non editions.

Controle : la variation annuelle publiee doit se retrouver a partir des valeurs lues. Une ligne
incoherente est signalee, jamais corrigee.

Sorties : data/raw/t3_offre/icco/communiques.json, data/raw/t3_offre/eca/*.pdf (bruts),
data/interim/icco_bilans_editions.csv, data/interim/eca_broyages.csv

Usage : PYTHONPATH=src .venv/Scripts/python.exe scripts/57_collecter_bilans_icco_eca.py
"""
import html
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ICCO = ROOT / "data/raw/t3_offre/icco/communiques.json"
ECA = ROOT / "data/raw/t3_offre/eca/WEBSITE-REPORT-WESTERN-STATS-Q3-2026.pdf"
URL_ICCO = ("https://www.icco.org/wp-json/wp/v2/posts?search=quarterly%20bulletin&per_page=100"
            "&orderby=date&order=asc&_fields=date,modified,link,title,content")
URL_ECA = "https://www.eurococoa.com/wp-content/uploads/" + ECA.name
LIGNES = {"production": r"^world (gross )?production", "broyages": r"^world grindings", "solde": r"^(global )?surplus",
          "stocks": r"^end.of.season stocks", "ratio": r"^stocks.*ratio"}
MOIS = {m: i for i, m in enumerate("january february march april may june july august september october november "
                                   "december".split(), 1)}


def telecharger(url: str, cible: Path) -> None:
    """Un brut deja present n'est jamais ecrase."""
    if cible.exists():
        return
    cible.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90) as r:
        cible.write_bytes(r.read())


def texte(h: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h)).replace("\xa0", " ")).strip()


def nombre(t: str) -> float | None:
    """« 3 592 », « – 4.9% », « +176 » ; None si la cellule n'est pas un nombre."""
    t = re.sub(r"\s", "", re.sub(r"[–—−]", "-", t)).rstrip("%")
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)
    return float(t) if re.fullmatch(r"[+-]?\d+(\.\d+)?", t) else None


def lire_icco(posts: list[dict]) -> pd.DataFrame:
    sortie = []
    for p in posts:
        titre = texte(p["title"]["rendered"])
        corps = p["content"]["rendered"]
        if not re.search(r"bulletin of cocoa statistics", titre, re.I) or "ratio" not in corps.lower():
            continue
        publie = pd.Timestamp(p["date"]).normalize()
        # Le site peut mettre en ligne apres la date imprimee : la plus tardive est retenue.
        m = re.search(r"(\d{1,2})(?:st|nd|rd|th)? (" + "|".join(MOIS) + r"),? (20\d\d)", texte(corps)[:200], re.I)
        imprime = pd.Timestamp(int(m[3]), MOIS[m[2].lower()], int(m[1])) if m else pd.NaT
        # Campagne lue dans l'en-tete du tableau : en 2026, l'ICCO retient la campagne en cours et
        # publie la precedente, une regle fondee sur la date de publication serait donc fausse.
        tete = texte(corps[:re.search(r"(?i)world (gross )?production(?=[^.]{0,80}</t[dh]>)", corps).start()]) \
            if "<table" in corps else ""
        vues = re.findall(r"(20\d\d) ?/ ?(?:20)?(\d\d)\b", tete[tete.lower().rfind("summary"):])
        campagne = f"{vues[-1][0]}/{vues[-1][1]}" if vues else None
        # Quelques en-tetes du site portent une campagne fausse (2007, 2011). Jusqu'a fevrier 2025, la
        # campagne suivie finit toujours l'annee de publication ; l'ecart est corrige et signale.
        attendue = f"{publie.year - 1}/{publie.year % 100:02d}"
        corrigee = publie < pd.Timestamp("2025-03-01") and campagne != attendue
        campagne = attendue if corrigee else campagne
        ligne = {"campagne_corrigee": corrigee, "titre": titre, "mis_en_ligne": publie, "date_imprimee": imprime, "modifie": p["modified"][:10],
                 "campagne": campagne, "lien": p["link"]}
        for tr in re.findall(r"(?is)<tr.*?</tr>", corps):
            c = [texte(x) for x in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", tr)]
            nom = next((k for k, motif in LIGNES.items() if c and re.search(motif, c[0], re.I)), None)
            if nom is None or f"{nom}_3" in ligne:
                continue
            v = [x for x in map(nombre, c[1:]) if x is not None]
            for i, x in enumerate(v[:5], 1):
                ligne[f"{nom}_{i}"] = x
        sortie.append(ligne)
    return pd.DataFrame(sortie)


def controler(t: pd.DataFrame) -> pd.DataFrame:
    """Retrouve la colonne de la campagne precedente par la variation publiee, a 2 kt pres."""
    ecarts = pd.DataFrame({j: (t["production_3"] - t[f"production_{j}"] - t["production_4"]).abs() for j in (1, 2)})
    t["colonne_precedente"] = ecarts.fillna(9e9).idxmin(axis=1).where(ecarts.min(axis=1) <= 2)
    for k in ("production", "broyages", "stocks", "ratio"):
        prec = pd.Series([t.at[i, f"{k}_{int(c)}"] if c == c else None for i, c in t["colonne_precedente"].items()],
                         index=t.index, dtype=float)
        t[f"{k}_precedente"] = prec
    t["ratio_recalcule"] = (t["stocks_3"] / t["broyages_3"] * 100).round(1)
    t["coherent"] = (t["colonne_precedente"].notna() & ((t["ratio_recalcule"] - t["ratio_3"]).abs() <= 0.15)
                     & ((t["broyages_3"] - t["broyages_precedente"] - t["broyages_4"]).abs() <= 2))
    # Authenticite : « estimation precedente » doit redonner l'edition d'avant, pour la meme campagne.
    autre = t["colonne_precedente"].map({"1": 2, "2": 1, 1: 2, 2: 1})
    for k in ("production", "broyages", "stocks"):
        meme = t["campagne"].eq(t["campagne"].shift()) & (autre == 2)
        rappel = pd.Series([t.at[i, f"{k}_{int(c)}"] if c == c else None for i, c in autre.items()], index=t.index, dtype=float)
        t[f"{k}_rappel_ecart"] = (rappel - t[f"{k}_3"].shift()).where(meme)
    t["disponible_le"] = t[["mis_en_ligne", "date_imprimee"]].max(axis=1)
    return t


def lire_eca() -> pd.DataFrame:
    from pypdf import PdfReader
    brut = "\n".join(p.extract_text() for p in PdfReader(ECA).pages)
    bloc = brut[brut.index("Quarterly Results"):brut.index("YTD Comparison")]
    lignes = []
    for annee, reste in re.findall(r"(?m)^\s*(20\d\d)\s+((?:\d{3},\d{3}\s+)+)", bloc):
        v = [int(x.replace(",", "")) for x in re.findall(r"\d{3},\d{3}", reste)]
        if len(v) > 1 and v[-1] == sum(v[:-1]):
            v = v[:-1]  # annee en cours : la derniere valeur est le cumul, pas un trimestre
        v = [None] * (4 - len(v)) + v
        lignes += [(int(annee), q, x) for q, x in zip((4, 3, 2, 1), v) if x]
    e = pd.DataFrame(lignes, columns=["annee", "trimestre", "tonnes"]).sort_values(["annee", "trimestre"])
    fin = pd.PeriodIndex.from_fields(year=e["annee"], quarter=e["trimestre"], freq="Q").end_time.normalize()
    # Publication vers la mi-mois suivant (15/10/2026, 16/07/2026, 16/04/2026, prevu 21/01/2027) : marge a 25 jours.
    return e.assign(fin_trimestre=fin, disponible_le=fin + pd.Timedelta(days=25)).reset_index(drop=True)


def main() -> None:
    telecharger(URL_ICCO, ICCO)
    telecharger(URL_ECA, ECA)
    t = controler(lire_icco(json.loads(ICCO.read_text(encoding="utf-8"))))
    t.to_csv(ROOT / "data/interim/icco_bilans_editions.csv", index=False, encoding="utf-8")
    e = lire_eca()
    e.to_csv(ROOT / "data/interim/eca_broyages.csv", index=False)
    print(f"ICCO : {len(t)} editions, {t['production_3'].notna().sum()} lues, {t['coherent'].sum()} coherentes")
    print(t.loc[~t["coherent"], ["mis_en_ligne", "titre", "production_1", "production_2", "production_3", "production_4",
                                 "broyages_3", "stocks_3", "ratio_3", "ratio_recalcule"]].to_string())
    print("Campagnes corrigees :", t.loc[t["campagne_corrigee"], "titre"].tolist())
    r = t[[f"{k}_rappel_ecart" for k in ("production", "broyages", "stocks")]]
    print(f"Rappel de l'edition precedente : {r.notna().all(axis=1).sum()} cas, identiques : {(r == 0).all(axis=1).sum()}")
    print(t.loc[(r.fillna(0) != 0).any(axis=1), ["mis_en_ligne", "campagne", *r.columns]].to_string())
    print("Retard de mise en ligne (jours) :", (t["mis_en_ligne"] - t["date_imprimee"]).dt.days.describe().round(1).to_dict())
    print(f"ECA : {len(e)} trimestres, {e['fin_trimestre'].min().date()} -> {e['fin_trimestre'].max().date()}")


if __name__ == "__main__":
    main()
