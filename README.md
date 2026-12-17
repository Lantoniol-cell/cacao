# Le prix du cacao : l'expliquer, le prévoir ?

Projet individuel du cours de machine learning en finance (emlyon). Il porte sur le contrat à terme de cacao de New York (CC=F), de 2005 à 2026, et pose deux questions : qu'est-ce qui a accompagné les mouvements passés du prix ? Pouvait-on les prévoir avec les informations publiées à l'époque ?

**Réponse courte :** aucun des modèles testés ne prévoit, de façon démontrée, le prix mieux que l'hypothèse « le prix ne bouge pas ». La volatilité est en partie prévisible, surtout à partir de son propre passé.

Site : https://lantoniol-cell.github.io/cacao/ (français) et https://lantoniol-cell.github.io/cacao/en/ (anglais).

## Méthode

1. Base : sélection de variables par LASSO parmi 287 candidates, puis régression linéaire (OLS).
2. Comparaison avec des séries temporelles (AR, HAR, GARCH), des modèles à régimes, des fondamentaux de l'offre et de la demande, et des combinaisons.
3. Chaque prévision porte sur une année que le modèle n'a pas vue. La période finale est 2022-2026.
4. Réussite : battre tous les benchmarks simples, après correction pour le nombre de tests, et avec un gain déjà positif avant 2022. Résultat : 0 test sur 90.

## Organisation

| Dossier ou fichier | Contenu |
|---|---|
| `protocole.md` | Règles d'analyse datées, écrites avant les calculs ; points 19 à 27 pour la version actuelle |
| `scripts/` | Collecte (01 à 32, 57), LASSO + OLS (54 à 56), autres modèles (59 à 63), données du site (64), actualisation quotidienne (40) |
| `src/cacao/` | Fonctions communes |
| `tests/` | Tests, dont ceux qui vérifient qu'aucune donnée future n'est utilisée |
| `outputs/metriques/` | Résultats chiffrés |
| `config/` | Familles de variables, événements et leurs sources |
| `site_v2/`, `site_v2_en/` | Sources Quarto du site ; les textes sont dans `site_v2/_textes.py` et `site_v2/_textes2.py` |
| `docs/` | Site publié (GitHub Pages) |
| `site/`, `site_en/` | Version précédente du site, conservée |
| `rapports_v2/` | Audit des données et rapport sur les modèles de volatilité |

Les données brutes ne sont pas dans le dépôt. Les données publiques se reconstruisent avec les scripts de collecte. Les cours Bloomberg sont sous licence : seuls des résultats agrégés sont publiés.

## Reproduire

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Ensuite, lancer les scripts dans l'ordre de leur numéro, avec `PYTHONPATH=src`. Les analyses qui utilisent Bloomberg demandent un accès à ces données.

Le code, les calculs et les textes du site ont été réalisés avec l'aide de Claude Code (Anthropic). Ce projet n'est pas un conseil d'investissement.
