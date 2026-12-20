"""Ecrit les pages .qmd (FR dans site_v2/, EN dans site_v2_en/) a partir d'une source unique.

Les deux langues partagent la meme structure et les memes calculs ; seuls les textes changent.
Les textes sont dans _textes.py (base LASSO + OLS), _textes2.py (pages V2) et _textes3.py (pages et ajouts V3). Usage : .venv/Scripts/python.exe site_v2/_generer.py
"""
import json
import re
from pathlib import Path

from _textes import DEPOT
from _textes2 import P
from _textes3 import AJOUTS, P3

ICI = Path(__file__).resolve().parent
NAV = [("index", "Accueil", "Home"), ("marche", "Marché", "Market"),
       ("Fondamentaux", "Fundamentals", [("fondamentaux", "Analyse fondamentale", "Fundamental analysis"), ("anticipations", "Anticipations du marché", "Market expectations"),
                                         ("donnees", "Données", "Data")]),
       ("Analyse quantitative", "Quantitative analysis", [("historique", "Épisodes et événements", "Episodes and events"), ("selection", "Sélection LASSO", "LASSO selection"),
                                                          ("regression", "Régression", "Regression"), ("interpretation", "Interprétation", "Interpretation"),
                                                          ("regimes", "Régimes", "Regimes"), ("prevision", "Prévisions historiques (V2)", "Historical forecasts (V2)"),
                                                          ("evaluation", "Évaluation des modèles", "Model evaluation")]),
       ("previsions", "Prévisions & Risques", "Forecasts & Risk"), ("suivi", "Suivi prospectif", "Live Tracking"),
       ("laboratoire", "Laboratoire de recherche", "Research Lab"), ("methode", "Méthode", "Method")]
# Nom du site (barre de navigation, titre des onglets) ; le sous-titre est ajoute en CSS (v3/_v3.scss).
MARQUE = ("CACAO", "CACAO")
# Pages recalculees a chaque rendu (freeze: false) : elles affichent la prevision du jour ou des resultats de laboratoire.
DYNAMIQUES = set(P3) | {"index", "fondamentaux", "methode", "evaluation"}
PAGES = {**P, **P3}
# Les anciennes adresses du site renvoient vers la page qui les remplace.
ALIAS = {"donnees": ["dictionnaire.html"], "evaluation": ["resultats.html"], "interpretation": ["familles.html", "impact.html"],
         "methode": ["exploratoire.html", "strategies.html"]}


def espaces(s: str) -> str:
    """Espaces insecables devant la ponctuation francaise, hors blocs de code."""
    m = re.split(r"(```.*?```|`[^`]*`)", s, flags=re.S)
    return "".join(x if k % 2 else re.sub(r" (?=[?!;%»]|:(?!:))", "\u00a0", x).replace("« ", "«\u00a0") for k, x in enumerate(m))


def ajouter(nom: str, corps: str, l: int) -> str:
    """Applique les ajouts V3 (_textes3.AJOUTS) au texte d'une page ; un repere introuvable est une erreur."""
    for op in AJOUTS.get(nom, []):
        bloc = op[-1][l]
        if op[0] == "debut":
            corps = bloc + "\n" + corps
        elif op[0] == "fin":
            corps = corps.rstrip("\n") + "\n\n" + bloc
        else:
            repere = op[1][l]
            if corps.startswith(repere):
                k = 0
            elif "\n" + repere in corps:
                k = corps.index("\n" + repere) + 1
            else:
                raise ValueError(f"{nom} ({('fr', 'en')[l]}) : repere introuvable : {repere}")
            if op[0] == "fin_section":
                k2 = corps.find("\n## ", k + 1)
                k = len(corps) if k2 < 0 else k2 + 1
            corps = corps[:k] + bloc + "\n" + corps[k:]
    return corps


def page(nom: str, l: int) -> str:
    titres, sous, blocs = PAGES[nom]
    q = lambda s: json.dumps(s, ensure_ascii=False)
    al = "".join(f"\n  - {a}" for a in ALIAS.get(nom, []))
    gel = "execute:\n  freeze: false\n" if nom in DYNAMIQUES else ""
    tete = f"---\ntitle: {q(titres[l])}\nsubtitle: {q(sous[l])}\n" + (f"aliases:{al}\n" if al else "") + gel + "---\n\n"
    debut = ("```{python}\n#| include: false\nimport sys\nsys.path.insert(0, '../site_v2')\nimport _lib as L\nimport _lib2 as V\nL.langue('"
             + ("en" if l else "fr") + "')\nF = L.faits()\nG = V.faits()\n" + ("import _lib3 as W\n" if nom in P3 or nom in AJOUTS else "") + "```\n\n")
    corps = ajouter(nom, "\n".join(b[l] for b in blocs), l)
    return (tete if l else espaces(tete).replace("title\u00a0:", "title:")) + debut + (corps if l else espaces(corps))


def config(l: int) -> str:
    entree = lambda n, f, e, m="      ": f"{m}- href: {n}.qmd\n{m}  text: {(f, e)[l]}\n"
    nav = "".join(f"      - text: {x[l]}\n        menu:\n" + "".join(entree(*y, m="          ") for y in x[2]) if isinstance(x[2], list) else entree(*x) for x in NAV)
    autre, lien, aria = [("English", "https://lantoniol-cell.github.io/cacao/en/", "English version"),
                         ("Français", "https://lantoniol-cell.github.io/cacao/", "Version française")][l]
    pied = [("Projet de recherche individuel, emlyon. Résultats de modèles, pas un conseil d’investissement.", "Cours et actualités du jour"),
            ("Individual research project, emlyon. Model results, not investment advice.", "Today’s price and news")][l]
    return f"""# Genere par site_v2/_generer.py : modifier ce script, pas ce fichier.
project:
  type: website
  output-dir: {('../docs', '../docs/en')[l]}
  render:
    - "*.qmd"
{('  resources:' + chr(10) + '    - v3/*.js' + chr(10) + '    - v3/donnees/*' + chr(10)) if l == 0 else ''}
lang: {('fr', 'en')[l]}

website:
  title: "{MARQUE[l]}"
  search: false
  navbar:
    collapse-below: xl
    left:
{nav}    right:
      - href: {lien}
        text: "{autre}"
        aria-label: "{aria}"
  page-footer:
    left: "{pied[0]}"
    right:
      - href: marche.qmd
        text: "{pied[1]}"
      - href: {DEPOT}
        text: "GitHub"

format:
  html:
    theme: [cosmo, {('', '../site_v2/')[l]}_theme.scss, {('', '../site_v2/')[l]}v3/_v3.scss]
    toc: true
    toc-depth: 2
    echo: false
    html-math-method: plain
    fig-responsive: true
    include-after-body: _langue.html

execute:
  freeze: auto
  echo: false
  warning: false

jupyter: python3
"""


if __name__ == "__main__":
    for l, d in enumerate((ICI, ICI.parent / "site_v2_en")):
        d.mkdir(exist_ok=True)
        for n in PAGES:
            (d / f"{n}.qmd").write_text(page(n, l), encoding="utf-8")
        (d / "_quarto.yml").write_text(config(l), encoding="utf-8")
    print("pages ecrites")
