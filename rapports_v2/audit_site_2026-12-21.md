# Audit scientifique, économique et pédagogique du site — 21 décembre 2026

Version locale : worktree `cacao-integration-b`, branche `v3-option-b`, sur la base du commit 9cd4ef4 (site en ligne).
Rien n'est publié ni commité. Aucun modèle, aucune donnée originale, aucun laboratoire et aucune prévision enregistrée n'a été modifié ; aucun nouveau calcul statistique n'a été lancé. Les seuls nouveaux chiffres affichés sont tirés des fichiers de résultats existants (décomptes de variables, de tests).

## 1. Audit page par page

Chaque page a été relue à partir du texte rendu (FR). Pour chacune : rôle dans la démarche, problèmes trouvés, suite donnée.

| Page | Étape de la démarche | Constats | Suite |
|---|---|---|---|
| Accueil | Entrée, synthèse | Cohérente (refaite le 21/12). Une formule distinguait « 5 séances à 12 mois » (V2) et « 1 séance à 12 mois » (laboratoires) : la V2 testait aussi 1 séance. Pas de parcours de lecture à l'échelle du site, pas de schéma de la démarche. | Formule corrigée. Ajout : parcours de lecture en 1, 5 et 15 minutes et approfondi ; schéma de la démarche en 12 étapes. |
| Marché | Tableau de bord, hors démarche | « ouverture 0 » affiché pour la séance du 18/12 (Yahoo ne fournit pas l'ouverture). Volatilité prévue à 20 séances différente de celle de Prévisions & Risques sans explication (deux versions du HAR). | Ouverture absente affichée « non fournie par la source ». Phrase ajoutée qui donne le chiffre de l'autre page et l'origine de l'écart. |
| Fondamentaux | 1. Comprendre le marché | Paragraphe V2 « p corrigée 0,019… le marché semble apprendre » sans dire que 0,019 portait sur 2 tests et que le réexamen sur 14 tests donne 0,055. Contradiction : « les stocks certifiés ne sont pas mesurés dans cette étude », alors que Cacao Fundamentals les a testés. Pas de rappel de la formation du prix d'un contrat à terme. | p replacée dans son contexte (2 tests, puis 0,055 sur 14) ; formulation au conditionnel. Stocks : « absents de la V2, testés ensuite par Cacao Fundamentals ». Nouvelle section « Comment se forme le prix » (cadre théorique, présenté comme tel). |
| Anticipations | 9. Autres méthodes | **Bogue** : la corrélation ICCO (tuile, tableau, note source) affichait 0,000 / 0,00 au lieu de −0,386 / −0,28 / +0,03 / −0,34. Le code lisait la valeur de référence (ρ = 0) au lieu de la valeur mesurée. Le bogue est aussi présent sur le site en ligne. | Corrigé (`antic_icco_resume`, champ `modele`). |
| Données | 3–4. Hypothèses, données | 328 / 251 / 287 bien expliqués. Les hypothèses économiques des huit familles n'étaient formulées nulle part. | Nouvelle section « Les hypothèses économiques » : pour chaque famille, l'hypothèse, le mécanisme de transmission, les notions économiques et ce que les données ont montré, avec un lien vers le détail. |
| Historique | 2. Déterminants | 13 tests de réaction aux événements (Holm sur 13), absents des 499 tests de décision. Rien ne le disait. | Note ajoutée : tests descriptifs, hors du décompte des 499. |
| Sélection | 5. Sélection | Cohérente. | Fil conducteur seulement. |
| Régression | 6. Estimation | Cohérente. Distingue bien l'inférence valide (2005-2015 / 2016-2026) et l'inférence exploratoire. | Fil conducteur seulement. |
| Interprétation | 7. Interpréter | Le tableau des familles indique 125 variables climatiques « testées » contre 132 candidates sur la page Données, sans explication. Vérifié dans `lasso_variables.csv` : 273 des 287 candidates sont entrées au moins une année dans le LASSO, et les 14 autres ont toujours été écartées par le prétraitement (couverture, variance, corrélation > 0,95). | Note du tableau complétée (273 sur 287, origine de l'écart 125 / 132). |
| Régimes | 9. Autres méthodes | Cohérente : distingue bien le temps réel de l'analyse après coup. | Fil conducteur seulement. |
| Prévisions historiques | 8. Tester la prévision | Le titre de la page (« Laboratoire de prévision ») différait du menu (« Prévisions historiques (V2) ») et pouvait se confondre avec le Laboratoire de recherche. Un lien renvoyait vers « Cours et actualités », ancien nom de la page Marché. | Titre aligné sur le menu, avec la date de fin dans le sous-titre ; lien renommé. |
| Évaluation | 8. Tester la prévision | « 90 tests de la V2… quatre laboratoires ont porté le total à 499 » : inexact, car les 499 comprennent aussi la V1 (80) et les stratégies (116). La V2 compte 96 tests, dont 90 comparaisons de prévision. | Encadré réécrit : 90 comparaisons de prévision, 6 autres tests V2, 499 tests au total, avec leur composition. |
| Laboratoire | 9–10. Autres méthodes, leçons des échecs | Cohérente (refaite le 21/12). | Fil conducteur seulement. |
| Prévisions & Risques | 11. Prévoir en probabilités | Cohérente : le HAR est bien relativisé (pas mieux que GARCH ou EWMA, P1 à P3) ; les amendements A2 sont signalés ; P7 est décrit comme une baisse du score de Brier, pas un taux de réussite. | Fil conducteur seulement. |
| Suivi prospectif | 12. Valider en temps réel | Dates exactes : émission le 20/12/2026 à 16 h 59 UTC, à partir de la clôture du 18/12. Statuts prospectif et rétrospectif corrects. | Fil conducteur seulement. |
| Méthode | Transversale | Les limites disaient « stocks certifiés non mesurés » (même contradiction que Fondamentaux). Les protocoles, amendements, références et registres étaient dispersés. Les horizons en mois et en séances n'étaient pas expliqués. | Limite reformulée (« absents de la V2 », testés ensuite). Nouvelle section « Protocoles, décisions et références » : index vers les amendements, limites, références, glossaire et registres, plus une note sur les horizons. |

## 2. Incohérences détectées et corrigées

1. **Corrélation ICCO affichée 0,000** (Anticipations) au lieu de ρ mesuré (P8 −0,280 ; P9 +0,034 ; P10 −0,339 ; P11 −0,386). Bogue de lecture du champ, aussi présent en ligne.
2. **p = 0,019** présentée sans contexte (Fondamentaux). C'était une correction sur 2 tests ; le réexamen sur 14 tests donne 0,055.
3. **Stocks certifiés** dits « non mesurés » (Fondamentaux, Méthode), alors que Cacao Fundamentals les a testés.
4. **90 / 499** (Évaluation) : la phrase laissait croire que les laboratoires seuls faisaient passer de 90 à 499 tests.
5. **125 / 132 variables climatiques** (Interprétation, Données) : écart non expliqué.
6. **13 tests d'événements** (Historique) : leur absence du décompte des 499 n'était pas signalée.
7. **« Ouverture 0 »** (Marché) : valeur manquante affichée comme un prix nul.
8. **Deux volatilités prévues à 20 séances** (Marché, Prévisions & Risques) : écart non expliqué.
9. **Titre « Laboratoire de prévision »** différent du menu, et lien vers l'ancien nom « Cours et actualités ».
10. **« 5 séances à 12 mois »** (Accueil) : la V2 testait aussi l'horizon d'une séance.
11. **Horizons en mois et en séances** : aucune équivalence n'était donnée. Ajoutée sur la page Méthode (20 séances ≈ 1 mois, 60 ≈ 3 mois, 120 ≈ 6 mois).

Aucun contenu existant n'a été supprimé. Le parcours en six liens de l'accueil (`acc_parcours`) a été remplacé par les quatre parcours de lecture, qui reprennent ses destinations. La fonction reste dans le code.

## 3. Vérification scientifique

| Point demandé | Vérification | Résultat |
|---|---|---|
| Corrélation ICCO −0,386 | `site_donnees.json`, décisions P8–P11, champ `modele` | Corrigé (point 1). |
| 90 comparaisons V2 et 499 tests | Inventaire des laboratoires : 505 lignes, dont 6 « non réalisable », donc 499. Projet principal : LASSO 14, V1 80, stratégies 116, V2 phase 2 24, phase 3 16, phase 4 4, phase 5 12 + 2, phase 6 24. Laboratoires : Cacao Lab 136, Fundamentals 30, Advanced 27, Risk Engine 14. | 90 = 14 + 24 + 16 + 12 + 24. Formulations alignées. |
| 251 / 287 / 328 | Page Données ; `lasso_candidates.csv` (287 : climat 132, biodiversité 36, géopolitique 34, coûts 24, investisseurs 19, demande 18, marchés 15, production 9) | Cohérent. 273 variables entrent effectivement dans le LASSO (point 5). |
| Mois et séances | Fondamentaux V2 en mois (3, 6, 12) ; tout le reste en séances | Équivalence ajoutée (point 11). |
| Réutilisation de 2022-2026 | Méthode (« la période finale a servi plusieurs fois »), Laboratoire (limites), Évaluation | Déjà dit clairement ; renvoyé depuis la page Méthode. |
| Portée des 9 résultats retenus | Laboratoire, section des résultats retenus | Tous portent sur la volatilité ou la dispersion, aucun sur la direction. Repris tel quel dans les fiches. |
| HAR relativisé par GARCH et EWMA | Prévisions & Risques (P1–P3 : écarts de CRPS < 0,2 %, non significatifs) ; Évaluation (GARCH gardé dans le MCS) | Correct. |
| Amendements après résultat | Laboratoire (A3 Advanced, A2 et A3 Risk Engine, Cacao Lab) ; Méthode (refonte LASSO décidée après les résultats V1, hybrides 700 → 600) | Correct ; centralisé depuis la page Méthode. |
| Dates des prévisions prospectives | Registre : émission le 20/12/2026 à 16:59:13 UTC, prix de référence du 18/12 ; registres des laboratoires classés « horizon entamé » ou « rétrospective » | Correct ; aucune prévision antidatée. |
| Corrélation, causalité, explication, prévision | Interprétation (« Robuste ou exploratoire ? »), Laboratoire (corrélation, causalité, prédiction), Régression | Correct. Les nouveaux textes économiques suivent la même règle : mécanisme = hypothèse, puis résultat observé. |

## 4. Ajouts pédagogiques et économiques

- **Fil conducteur** (`site_v2/_parcours3.py`) : en tête des 14 pages d'analyse, un bandeau donne l'étape de la démarche (12 pastilles cliquables) et une fiche de lecture repliée. La fiche reprend : question, intérêt économique, données, méthode, résultats, interprétation, limites et place dans le projet. En fin de page, une carte « Étape suivante » mène à la page suivante. Le contenu des fiches résume les pages ; leurs chiffres ont été vérifiés un à un dans les textes rendus.
- **Hypothèses économiques des huit familles** (page Données) : hypothèse, mécanisme de transmission, notions (élasticités, stocks, théorie du stockage, coût de portage, prime de risque, efficience informationnelle, asymétrie d'information), puis ce que les données ont montré, avec un lien vers la page de détail. Les mécanismes sont présentés comme des hypothèses théoriques, jamais comme des relations démontrées.
- **Formation du prix d'un contrat à terme** (page Fondamentaux) : cadre théorique, signalé comme tel.
- **Schéma de la démarche en 12 étapes et parcours de lecture** (accueil).
- **Index méthodologique** (page Méthode) : amendements, limites, références, glossaire, registres, horizons. Les références restent à un seul endroit (Laboratoire, 25 entrées), pour ne pas les dupliquer.

## 5. Tests techniques (21 décembre 2026, version locale)

| Contrôle | Résultat |
|---|---|
| Rendu Quarto complet, FR puis EN (Quarto 1.11.9) | Réussi, aucune erreur dans les journaux |
| `tests/test_site_v3.py` (ancres, liens, scripts, absence de « ::: », pages EN sans français, registre inchangé) | 63 réussis sur 63 |
| Vérification de tous les liens internes (`href` vers une page et une ancre) sur les 34 pages FR et EN | 0 lien cassé |
| Feuille de style : une seule version utilisée par les 34 pages | Oui ; versions intermédiaires non suivies supprimées |
| Les 32 pages FR et EN des 16 pages auditées répondent (serveur local) | 200 partout ; fil conducteur et « étape suivante » présents sur les 14 pages d'analyse dans les deux langues |
| Corrélation ICCO affichée | −0,386 (tuile), −0,39 (note source) |
| Marché, séance du 18/12 | « ouverture non fournie par la source » |
| Console du navigateur (Prévisions & Risques, Anticipations, Accueil) | Aucune erreur |
| Affichage mobile (375 px) et anglais | Contrôlé sur Évaluation (EN) : bandeau et pastilles passent à la ligne correctement |
| Registre des prévisions, données, modèles, laboratoires | Aucun fichier modifié (`git status` : seuls `site_v2`, `site_v2_en`, `docs` et ce rapport) |

## 6. Limites qui demeurent

- **Ordre du menu et ordre de la démarche.** Ils diffèrent : le menu regroupe Fondamentaux, Anticipations et Données. Le fil conducteur suit l'ordre scientifique et le menu n'a pas été réorganisé. C'est à décider si vous le souhaitez.
- **Références.** Elles sont centralisées sur la page Laboratoire. Les pages V2 citent peu de références dans le texte : aucune n'a été ajoutée, faute de source vérifiée pour chaque affirmation.
- **Graphiques des mécanismes économiques.** Ils n'ont pas été ajoutés : il aurait fallu tracer des relations non estimées dans le projet, donc des données inventées. Les mécanismes sont décrits en texte, et chacun renvoie aux résultats mesurés.
- **Fiches de lecture.** Leur texte est rédigé à la main. Si un résultat change à l'avenir (nouvelle étude), les fiches devront être relues ; elles ne se mettent pas à jour seules, contrairement aux tuiles.
- **Limites scientifiques inchangées.** Période finale réutilisée, tests non indépendants, peu de fenêtres longues, modèles surtout linéaires, facteurs absents (swollen shoot, prix garantis, orpaillage), suivi prospectif encore trop court pour conclure.
