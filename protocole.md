# Protocole d'analyse

**Statut : validé par l'utilisatrice le 2026-11-07. Exécution permise seulement après la fin de la phase 1.** Ce fichier est figé avant tout résultat de modèle à facteurs. Toute modification ultérieure doit être datée et justifiée ici.

**Point validé à la même date :** la production FAOSTAT forme la famille `production_offre`, et la famille demande devient `demande_substituts`. Le total passe à 8 familles, confirmé par l'utilisatrice le 2026-11-07. La présentation devra le signaler, car le sujet initial en comptait 7.

Le benchmark sans facteurs a déjà été calculé avant ce protocole. Ses résultats ont donc pu influencer ces règles.

## 1. Question et cibles

Quelle famille de facteurs apporte le plus d'information sur le cacao, hors échantillon ?

Matrice d'horizons demandée par l'utilisatrice le 2026-11-07 :

| Horizon | Séances | Sens du rendement | Volatilité réalisée |
|---|---:|---|---|
| Très court terme | 1 | Oui | Non : une seule séance ne donne pas de volatilité |
| Très court terme | 5 | Oui | Oui |
| Moyen terme | 20 | Oui | Oui |
| Long terme, agronomique | 60 | Oui | Oui |
| Long terme, agronomique | 120 | Oui | Oui |

Soit 9 comparaisons. Le but est de voir où se situe le signal, du court terme au long terme agronomique.

## 2. Données

- Axe : séances de `CC=F`, dataset `data/processed/dataset_quotidien.parquet`.
- Une variable n'entre qu'une fois disponible, strictement avant la séance.
- Sont exclus des variables : `cible_*`, `passage_dans_*`, `saut_echeance`, `ROBUSTESSE_*`.
- Pas de niveau brut non stationnaire. Prix, taux de change et positions entrent en variations ou en anomalies.
- Pluie : ERA5 quotidien et CHIRPS mensuel. La pluie NASA sert au test de robustesse.

## 3. Variables et familles

Répartition dans `config/familles.yaml`. Pays retenus pour les variables par pays : Côte d'Ivoire, Ghana, Indonésie, et l'indice mondial. Les poids des familles sont appris par le modèle, jamais fixés à la main.

Fenêtres selon l'horizon :
- 1 et 5 séances : 5 et 20 jours.
- 20 séances : 20 et 60 jours.
- 60 et 120 séances : 60 et 120 jours.

## 4. Validation

- Tests par année civile, de 2010 à 2026, entraînement sur tout le passé.
- Purge : strictement égale à l'horizon `h` (1, 5, 20, 60 ou 120 séances) entre l'entraînement et le test.
- Hyperparamètres fixés à l'avance, sans réglage sur les périodes de test.
- `random_state=42`.

| Modèle | Réglages |
|---|---|
| Random Forest | 500 arbres, 20 observations minimum par feuille, `max_features` racine carrée |
| Gradient Boosting (`HistGradientBoosting`) | 300 itérations, taux 0,03, profondeur 3, 50 observations minimum par feuille |

Le meilleur des deux n'est pas choisi sur le test : le Gradient Boosting est le modèle principal, la Random Forest sert de contrôle.

## 5. Benchmarks à battre

Meilleur des modèles sans facteurs, sur 2010-2026 (`outputs/metriques/benchmark.csv`) :

| Horizon | Sens brut | Sens, lecture de contrôle | RMSE volatilité |
|---:|---:|---:|---:|
| 1 | 0,501 | 0,502 sans passage | Sans objet |
| 5 | 0,503 | 0,500 sans passage | 0,201 |
| 20 | 0,542 | 0,514 sans passage | 0,116 |
| 60 | 0,514 | 0,500 sans sauts | 0,093 |
| 120 | 0,500 | 0,513 sans sauts | 0,106 |

**Lecture de contrôle.** Jusqu'à 20 séances, on retire les fenêtres contenant un passage d'échéance. À 60 et 120 séances, 95 à 98 % des fenêtres en contiennent un : il ne reste que 138 lignes à 60 séances et aucune à 120. On utilise donc une cible où les jours de saut sont mis à zéro.

## 6. Critères de réussite

- **Métriques :** RMSE pour la volatilité, exactitude équilibrée pour le sens, AUC en complément.
- **Modèle réussi :** il bat le benchmark sur l'ensemble 2010-2026 **et** en lecture de contrôle, avec un intervalle de confiance de l'écart qui exclut zéro. Le bootstrap utilise des blocs de `max(20, h)` séances.
- **Tests multiples :** 9 comparaisons augmentent le risque de faux signal. L'intervalle est donc porté à 99,4 % (correction de Bonferroni, 5 % divisés par 9).
- **Prudence à long terme :** sur 2010-2026, il n'y a qu'environ 200 fenêtres indépendantes à 20 séances, 70 à 60 séances et 35 à 120 séances. Un résultat à long terme repose sur peu d'observations indépendantes et sera présenté comme tel.
- Les périodes 2010-2023 et 2024-2026 sont toujours présentées séparément.
- Si aucun modèle ne bat le benchmark sur une cible, on conclut qu'il n'y a pas de signal démontré sur cette cible. Aucune hiérarchie de familles n'est alors présentée comme un résultat.

## 7. Mesure de l'impact des familles

- **Mesure principale :** retrait d'une famille à la fois, puis perte de performance hors échantillon.
- **Mesure secondaire :** SHAP absolu moyen, agrégé par famille, sur les périodes de test.
- Une part SHAP moyenne n'est pas un effet causal, et les corrélations entre familles la répartissent. Tout désaccord entre les deux mesures sera publié.
- Les familles n'ont pas la même taille (42 variables pour le climat, 11 pour le marché à 20 séances). La somme SHAP favorise les grandes familles : elle sera aussi publiée par variable. Le retrait d'une famille, mesure principale, est moins exposé à ce biais.
- Poids comparés avant 2024 et à partir de 2024.

## 8. Tests de robustesse prévus

1. Pluie NASA à la place d'ERA5 et CHIRPS.
2. Sans 2024-2026.
3. Random Forest à la place du Gradient Boosting.
4. Exclusion des fenêtres de passage d'échéance.
5. Prévisions GEFS, avec et sans le test de météo parfaite.
6. MapSPAM 2020 corrigé et poids ICCO, si le temps le permet.

Toute analyse non listée ici sera présentée comme exploratoire.

## 9. Limites déjà connues

- Sauts de `CC=F` aux passages d'échéance, repérés après coup.
- Reprévisions GEFS 2005-2019, produites après coup.
- Chiffres FAOSTAT révisés, pas ceux connus à l'époque.
- Biais humide de la NASA en 2020-2023 sur l'humidité, et dérive d'ERA5 face à CHIRPS en Afrique de l'Ouest.
- Délais de publication en partie supposés.

## 10. Calendrier

Date limite de collecte : **2026-11-10 au matin**. Ce qui n'est pas prêt passe en extension.

## 11. Amendement du 2026-11-08 — analyses exploratoires, validé par l'utilisatrice le 2026-11-08

Les stocks certifiés ICE pourront être exportés plus tard depuis Bloomberg par l'utilisatrice. Ils sont une extension et n'entrent pas dans ces analyses.

Ces analyses sont ajoutées **après** les résultats principaux et la robustesse, qui ne montrent aucun signal. Elles sont exploratoires et ne remplacent pas la conclusion principale. Leurs règles sont fixées ici avant tout calcul. Les réglages des modèles et la validation chronologique restent ceux du point 4. Gradient Boosting seulement.

**A. Écart à la tendance, 60 et 120 séances.**
- D_t = log(P_t) − log(moyenne mobile de 120 séances de P_t), où P est le prix de `cacao_close`.
- Cibles : signe et valeur de D_{t+h} − D_t.
- Benchmark : régression linéaire de la cible sur D_t, estimée sur le passé de chaque pli.
- Lecture de contrôle : la cible sans sauts, avec les rendements des jours de passage mis à zéro.
- 4 comparaisons.

**B. Volatilité au-delà du HAR, 5, 20, 60 et 120 séances.**
- Benchmark : régression linéaire de `cible_vol_h` sur les volatilités passées à 5, 20 et 60 séances, estimée sur le passé de chaque pli.
- Modèle : les facteurs prévoient le résidu du HAR, et la prévision finale est HAR plus le résidu prévu.
- Mesures : RMSE (principale) et QLIKE.
- 4 comparaisons.

**C. Régime de volatilité et famille `investisseurs_biais`.**
- Régime haut à la séance t : volatilité réalisée sur 60 séances au-dessus du 80e centile de ses valeurs strictement passées.
- Perte au retrait de la famille, calculée séparément en régime haut et bas, sur les 9 cibles du point 1.
- Découpage 2010-2023 contre 2024-2026, montré à titre descriptif.
- 18 comparaisons.

**Correction pour tests multiples.** Bonferroni à l'intérieur de chaque bloc : intervalle de 98,75 % pour A et B (5 % divisés par 4), de 99,72 % pour C (5 % divisés par 18).

**Interdits (point 11).**
- Aucune série de stocks n'est disponible. Aucun résidu face aux stocks ne sera calculé avec des données inventées.
- Aucun réglage ne change après avoir vu ces résultats.

## 12. Module d'impact de la météo sur la production — règles fixées le 2026-11-08, avant calcul

Module demandé par l'utilisatrice le 2026-11-08. C'est une analyse exploratoire, hors de la question principale sur le prix.

**Constat préalable sur les données.** De 1991 à 2024, le **rendement** FAOSTAT est presque entièrement estimé par la FAO (code E) pour la Côte d'Ivoire (29 années sur 34), le Cameroun (29), le Ghana (17) et le Nigeria (15). En Côte d'Ivoire, il reste vers 500 kg/ha presque chaque année. La **production**, elle, est officielle (code A) dans la plupart des cas. La cible est donc la production, pas le rendement.

**Cible.** Logarithme de la production FAOSTAT, par pays et par an, pour les 9 pays, de 1991 à 2024.

**Météo.** Moyenne des points de chaque pays, pondérée par MapSPAM 2010.
- Pluie : total annuel CHIRPS, centré-réduit dans chaque pays sur 1991-2024, pour l'année N et l'année N−1 (l'année de récolte FAOSTAT ne coïncide pas avec la campagne), plus le carré de chacun, car un déficit comme un excès peuvent nuire.
- Température : moyenne annuelle de T2M_MAX de la NASA, centrée-réduite dans chaque pays, pour N et N−1. Elle n'est disponible que depuis 2005 : modèle séparé sur 2005-2024.

**Modèle.** Moindres carrés avec effets fixes pays, effets fixes année et tendance linéaire propre à chaque pays (expansion des surfaces).

**Inférence.**
- Erreurs regroupées par pays. Avec seulement 9 groupes, chaque coefficient de pluie est testé par **bootstrap sauvage par pays sous l'hypothèse nulle** (poids de Rademacher, les 512 combinaisons énumérées).
- Test global de la pluie par **permutation** : on mélange les années de la météo à l'intérieur de chaque pays, 2 000 tirages, et on compare le gain de R² intra-pays.
- Seuil de 5 %.

**Contrôles prévus.**
1. Placebo : la pluie de l'année N+1 ne doit pas expliquer la production de l'année N.
2. Observations officielles seulement (code A).
3. Sans l'Indonésie.
4. Sans les tendances par pays.

**Lecture.** La météo ne dépend pas de la production, ce qui permet une lecture causale prudente. Mais les données de production sont imparfaites, les poids MapSPAM sont fixes et il n'y a que 9 pays. Un résultat nul ne prouvera pas l'absence d'effet.

## 13. Régression des rendements cumulés — règles fixées le 2026-11-08, avant calcul

Analyse demandée par l'utilisatrice le 2026-11-08. Elle est exploratoire, car décidée après les résultats principaux.

**Cible.** Rendement simple futur R = (P(t+h) − P(t)) / P(t), avec h dans {1, 5, 20, 60, 120} séances et P = `cacao_close`.

**Modèle.** Gradient Boosting en régression, avec les réglages du point 4 et les variables de `construire(d, h)`. Validation annuelle de 2010 à 2026, purge de h séances.

**Benchmarks.**
- Marche aléatoire : rendement prévu nul, donc prix prévu égal à P(t).
- Moyenne passée : moyenne des rendements de l'entraînement de chaque pli.
- Le meilleur des deux sur 2010-2026 sert de référence.

**Mesures.**
- RMSE sur les **rendements** (principale). On ne juge pas sur le prix reconstruit, dont l'erreur est dominée par P(t).
- MAE et part de signes correctement prévus, en complément.

**Réussite.**
- Battre le benchmark sur 2010-2026 **et** en lecture de contrôle, avec un intervalle bootstrap à **99 %** qui exclut zéro (Bonferroni : 5 % divisés par 5 horizons), par blocs de max(20, h) séances.
- Lecture de contrôle : sans fenêtres de passage d'échéance jusqu'à 20 séances. À 60 et 120 séances, rendement recalculé avec les jours de saut mis à zéro.

**Affichage.** La courbe de prix prévu, P(t) × (1 + R̂), n'est tracée sur le site **que si** le benchmark est battu.

## 14. Phase 2 expérimentale : système de prévision du prix — règles fixées le 2026-11-08, avant calcul

Demandée par l'utilisatrice le 2026-11-08. **Le protocole initial (points 1 à 10) et ses résultats restent intacts et servent de référence.** Tout ce qui suit est une nouvelle phase, exploratoire, présentée séparément.

**Cadre commun, identique au point 4.**
- Validation annuelle 2010-2026, entraînement sur le passé, purge de h séances.
- Mêmes variables `construire(d, h)` et mêmes délais de disponibilité.
- Horizons h : 1, 5, 20, 60 et 120 séances.

**Cible ajoutée : le prix en $/t à t+h.**
- (a) Prévision du log-rendement, puis prix reconstruit : P̂ = P(t) × exp(r̂).
- (b) Prévision directe du niveau P(t+h) par Gradient Boosting, avec P(t) parmi les variables. Les arbres ne savent pas extrapoler au-delà des prix déjà vus, d'où une faiblesse attendue au-dessus des anciens records.
- (c) Prévision probabiliste :
  - quantiles 5, 25, 50, 75 et 95 % du log-rendement par Gradient Boosting (perte quantile) ;
  - intervalle log-normal tiré de la volatilité prévue par le HAR.

**Benchmarks du prix.**
- Marche aléatoire, P̂ = P(t) (référence principale).
- Dérive : moyenne passée des rendements.
- **Courbe des futures** (contrats proches et suivants, écarts, pente, contango et backwardation) : prévue, mais **non disponible**. Yahoo ne garde pas les contrats expirés. Elle sera ajoutée si l'utilisatrice exporte un historique depuis Bloomberg (contrats génériques CC1 à CC6, ou contrats datés).

**Modèles.**
- Gradient Boosting et Random Forest, avec les réglages du point 4.
- AR : régression linéaire sur les seuls rendements et volatilités passés du cacao.
- ARX régularisé : Ridge sur toutes les variables.
- Elastic Net.
- Ridge et Elastic Net : intensité de régularisation choisie **uniquement sur l'entraînement**, par validation chronologique interne (4 découpes, écart de h séances).
- Les modèles qui exigent une installation (GARCH, Markov Switching, LightGBM, XGBoost, CatBoost) viendront dans une étape suivante, seulement s'ils sont justifiés.

**Fenêtres d'entraînement**, pour le Gradient Boosting et le Ridge :
- tout l'historique (référence) ;
- fenêtre glissante de 5 ans (1 260 séances) ;
- 3 dernières années (756 séances) ;
- pondération adaptative, avec des poids qui décroissent de moitié tous les 2 ans ;
- modèle par régime : un modèle pour la haute volatilité, un pour la basse. Le régime est défini comme au point 11 C (volatilité 60 séances au-dessus du 80e centile de son passé strict), et le modèle est choisi selon le régime connu à la date de prévision.

**Volatilité.** HAR (référence) sur les mêmes fenêtres.

**Mesures.**
- Prix : MAE et RMSE en $/t, erreur absolue en pourcentage (le prix ne s'approche jamais de zéro), RMSE du log-rendement (mesure principale) et erreur directionnelle.
- Sens, déduit du signe de r̂ : exactitude, exactitude équilibrée, précision, rappel, F1 et matrice de confusion.
- Volatilité : MAE, RMSE, et erreur sur les 10 % de périodes les plus agitées.
- Intervalles : couverture empirique à 50 % et 90 %, largeur moyenne, calibration (couverture observée pour chaque niveau nominal).
- **Analyses par situation :** calme (2010-2023), crise (2024-2026), fortes hausses (10 % des rendements futurs les plus hauts), fortes baisses (10 % les plus bas), retournements (le rendement futur sur h est de signe opposé au rendement passé sur h).

**Inférence.** Écart de RMSE du log-rendement face à la marche aléatoire, bootstrap par blocs de max(20, h) séances, intervalle à 99 %. En plus, contrôle du taux de fausses découvertes (Benjamini-Hochberg, 5 %) sur l'ensemble des comparaisons, car elles sont nombreuses. Une configuration n'est dite meilleure que si les deux critères sont remplis.

**Règles.**
- Aucun réglage n'est fait sur les années de test.
- Aucune configuration n'est retenue a posteriori comme « le » modèle sans être présentée parmi toutes les autres.
- Les résultats négatifs sont publiés.
- Une prévision de prix n'est affichée comme utilisable que si elle bat la marche aléatoire selon la règle ci-dessus.

## 15. Outil de positionnement sur les futures cacao (New York et Londres) — règles fixées le 2026-11-08, avant calcul, validées par l'utilisatrice le 2026-11-08

Demandé par l'utilisatrice le 2026-11-08 : un outil quantitatif pour prendre des positions en swing trading ou à moyen terme. **Le système recommande, l'utilisatrice décide.** Exploratoire, présenté à part. Les points 1 à 14 et leurs résultats ne changent pas.

**Statut des sorties.** Ce sont des résultats de modèle testés sur le passé, pas un conseil en investissement. La décision, la taille réelle des positions et le risque en argent réel restent à l'utilisatrice.

**Point de départ, tiré de la phase 2.**
- Aucun modèle ne prévoit la direction mieux que la marche aléatoire (0 comparaison sur 80). Les modèles à facteurs ne servent donc **pas** de signal d'entrée.
- Le HAR prévoit correctement la volatilité. Il sert à **dimensionner** les positions et à placer les stops.
- Les signaux testés sont des règles fixées à l'avance et connues de la littérature sur les futures de matières premières. Elles n'ont rien à ajuster, donc rien ne peut être réglé sur la période de test.

### 15.1 Données

| Donnée | Source | Statut |
|---|---|---|
| CC1 à CC6 Comdty (New York, $/t) : ouverture, plus haut, plus bas, clôture, volume, intérêt ouvert, contrat réel (FUT_CUR_GEN_TICKER) | Export Bloomberg de l'utilisatrice | En attente |
| Générique de Londres, 1 à 6 (£/t, ticker à confirmer sur le terminal), mêmes champs | Export Bloomberg | En attente |
| GBPUSD Curncy, clôture | Export Bloomberg | En attente |
| Premier jour de notification et dernier jour de cotation de chaque contrat | Bloomberg (DES ou CT) | En attente |
| Volatilité implicite à la monnaie à 30 jours, contrat proche | Bloomberg (champ à identifier avec FLDS) | En attente, facultative |
| Stocks certifiés ICE | Bloomberg | En attente, facultative |
| COT de l'ICE Futures Europe (Londres) | Site de l'ICE, gratuit | À collecter |
| Fiches techniques des contrats (taille, échelon de cotation) et marges initiales actuelles | Site de l'ICE | À collecter |
| COT de la CFTC, taux court américain (IRX) | Déjà dans le dataset | Disponible |
| Suivi quotidien après l'export | Contrats vivants sur Yahoo pour New York ; source gratuite pour Londres **à trouver**, sinon mise à jour Bloomberg à la main | À vérifier |

- Aucune donnée manquante n'est inventée.
- Un bloc absent (Londres, échéances, volatilité implicite) entraîne l'abandon des stratégies qui en dépendent. L'abandon est signalé, sans substitut.
- Les fichiers bruts restent dans `data/raw/` et ne vont pas sur GitHub.

### 15.2 Série négociable

- **Position simulée sur un contrat réel**, jamais sur le générique brut, dont les passages d'échéance créent des sauts de prix qui ne sont pas des gains.
- **Passage au contrat suivant 10 séances avant le premier jour de notification.** Ces dates sont connues à l'avance, donc il n'y a pas de regard vers le futur.
- **Rendement quotidien** = variation du contrat détenu. Le jour du passage, la position est clôturée sur l'ancien contrat et ouverte sur le nouveau, au même cours de clôture, et le coût d'un aller-retour est compté.
- **Exécution** : signal calculé à la clôture t, ordre exécuté à la clôture t+1.
- **Rendement en excès** : le rendement d'un future est déjà un rendement en excès, car seule la marge est immobilisée. Les intérêts du capital au taux court (IRX) sont comptés à part et ne servent pas à juger les stratégies.

### 15.3 Stratégies, liste fermée

**Références**
- R0 : aucune position.
- R1 : acheteur en permanence, avec passages d'échéance.

**Tendance (time-series momentum, Moskowitz, Ooi et Pedersen, 2012)**
- T20, T60, T120, T250 : acheteur si le rendement des L dernières séances est positif, vendeur sinon.
- TC : moyenne des 4 signaux (exposition de −1 à +1).

**Carry (Koijen, Moskowitz, Pedersen et Vrugt, 2018)**
- C1 : acheteur en backwardation, vendeur en contango. Pente = log(2e contrat) − log(1er contrat), ramenée à l'année avec l'écart d'échéance.

**Combinaison**
- TC+C1 : moyenne des deux signaux.

**Écart entre Londres et New York**
- L-NY : Londres converti en $/t avec GBPUSD, écart en log face à New York.
- Score z de l'écart sur les 250 séances strictement passées.
- Au-delà de +2 : vendeur de l'écart (Londres vendu, New York acheté). En deçà de −2 : acheteur de l'écart. Sortie quand le score repasse 0.
- Mise en garde : les deux contrats n'ont pas les mêmes origines livrables. L'écart peut donc dériver durablement, sans revenir à zéro.

**Hors de la liste, et pourquoi**
- Signal tiré des modèles à facteurs ou du Gradient Boosting : la phase 2 n'a montré aucune capacité de prévision de la direction.
- Toute stratégie ajoutée après coup sera rangée à part, en plus de cette liste, avec ses règles écrites avant le calcul.

Toutes les stratégies sont testées sur New York et sur Londres (sauf L-NY, qui utilise les deux marchés).

### 15.4 Taille des positions, stops, fréquence

**Taille**
- Exposition = signal × min(15 % / σ̂, 1,5), où σ̂ est la volatilité annualisée prévue par le HAR à 20 séances. L'exposition est la valeur des contrats rapportée au capital.
- Le HAR est réajusté chaque année sur le passé seulement, comme au point 14.
- Contrôle : même règle avec la volatilité passée sur 60 séances, pour mesurer l'apport du HAR.

**Stops**
- Version principale : sans stop.
- Variante : stop suiveur à 3 fois l'étendue moyenne sur 20 séances, calculée avec les plus hauts et les plus bas, et sortie jusqu'au signal suivant.

**Fréquence de révision**
- Swing : révision chaque séance, pour T20, T60 et L-NY.
- Moyen terme : révision toutes les 5 séances, pour T120, T250, TC, C1 et TC+C1.

### 15.5 Coûts

- **Hypothèse de base** : 1 échelon de cotation de glissement par côté (10 $ par contrat à New York, 10 £ à Londres, à confirmer sur les fiches de l'ICE), plus 5 $ (ou 5 £) de commission par côté et par contrat.
- **Sensibilité** : coûts doublés.
- Si l'utilisatrice donne les frais réels de son courtier, ils remplacent l'hypothèse de base, et l'hypothèse doublée est gardée comme contrôle.

### 15.6 Périodes et mesures

**Périodes**
- Ensemble : de la première date où toutes les données utiles existent (après 250 séances de démarrage) jusqu'en 2026.
- Calme : jusqu'à fin 2023.
- Crise : 2024 à 2026.

**Mesures, nettes de coûts**
- Rendement et volatilité annualisés, ratio de Sharpe calculé sur le rendement des futures (déjà en excès du taux court).
- Perte maximale depuis un sommet, ratio de Calmar, pire mois.
- Part des séances gagnantes, durée moyenne de détention.
- Rotation annuelle et part des coûts dans le résultat brut.

### 15.7 Inférence et critère de validation

- **Comparaison** : écart de ratio de Sharpe face à R0 (Sharpe nul) et face à R1. Bootstrap par blocs de 60 séances, intervalle à **99 %**.
- **Correction** : Benjamini-Hochberg à 5 % sur l'ensemble des combinaisons (stratégie × marché × taille × stop × coûts).
- **Complément** : Sharpe dégonflé (Bailey et López de Prado, 2014), qui tient compte du nombre de stratégies essayées.

**Une stratégie est dite validée seulement si les cinq conditions sont réunies :**
1. Sharpe net de coûts supérieur à celui de R1, avec un intervalle à 99 % qui exclut zéro, et retenue par Benjamini-Hochberg.
2. Sharpe positif à la fois sur la période calme et sur la période de crise.
3. Résultat toujours positif avec les coûts doublés.
4. Résultat du même signe sur New York et sur Londres (sauf L-NY).
5. Perte maximale inférieure à celle de R1.

### 15.8 L'outil

Mis à jour après chaque clôture par le script quotidien.

**Pour chaque marché**
- État de la courbe : pente, contango ou backwardation.
- Volatilité prévue par le HAR et intervalle à 90 %.
- Signal de chaque stratégie de la liste, avec son historique et ses performances nettes.

**Pour les stratégies validées seulement**
- Recommandation : acheteur, vendeur ou neutre.
- Exposition conseillée par la règle, et nombre de contrats pour un capital saisi par l'utilisatrice.
- Niveau du stop de la variante.
- Rappel de la marge initiale actuelle de l'ICE.

**Si aucune stratégie n'est validée**
- L'outil affiche « aucune règle validée ».
- Il montre les indicateurs, sans recommandation.

Sur le site public, seuls des résultats calculés sont montrés. Les séries brutes de Bloomberg, qui sont sous licence, ne sont pas publiées.

### 15.9 Règles

- Aucun paramètre n'est modifié après avoir vu un résultat : fenêtres, seuils, cible de volatilité, plafond, stop, coûts.
- Toutes les stratégies de la liste sont présentées, y compris les perdantes.
- Les résultats négatifs sont publiés.
- Aucun calcul sur les rendements de stratégie avant la validation de ce point par l'utilisatrice (validé le 2026-11-08, sans modification).

## 16. Amendement du 2026-12-09 : date de passage au contrat suivant (point 15.2), validé par l'utilisatrice le 2026-12-09, avant calcul

**Constat sur les données, avant tout calcul de rendement.** L'export Bloomberg du 2026-12-08 donne, pour chaque contrat, le premier jour de notification (`FUT_NOTICE_FIRST`) et le dernier jour de cotation (`LAST_TRADEABLE_DT`).
- À Londres, le premier jour de notification tombe après le dernier jour de cotation pour 145 contrats sur 199.
- Appliquée telle quelle à Londres, la règle du point 15.2 (« 10 séances avant le premier jour de notification ») pourrait donc placer le passage au contrat suivant après la fin de la cotation.

**Règle modifiée, pour New York et Londres.** Le passage au contrat suivant a lieu **10 séances avant la plus proche des deux dates** : le premier jour de notification ou le dernier jour de cotation.
- Les deux dates sont connues à l'avance, donc il n'y a toujours pas de regard vers le futur.
- À New York, où le premier jour de notification vient avant la fin de la cotation, la règle ne change rien.
- Le reste du point 15.2 est inchangé : exécution, coût d'un aller-retour au passage, rendement en excès.

**Nettoyage de l'export, fixé avant calcul.** La ligne du jour de l'extraction (2026-12-08) est exclue de toutes les séries Bloomberg, car elle a pu être relevée en cours de séance.

**Ce que l'amendement ne change pas.** Les points 1 à 15, leurs réglages et leurs résultats déjà calculés restent tels quels.

## 17. Précisions d'implémentation du point 15, écrites le 2026-12-09 avant le premier calcul de stratégie

Ces précisions ne changent aucun paramètre du point 15 (fenêtres, seuils, cible de 15 %, plafond de 1,5, stop à 3 fois l'étendue moyenne, coûts). Elles tranchent ce que le texte laissait ouvert. Elles sont écrites avant de voir le moindre résultat, et l'utilisatrice peut les contester.

**Séries et calendrier**
- Rendements : ceux de la série négociable (`data/processed/bbg_serie_negociable.parquet`).
- Chaque marché suit ses propres séances. Pour L-NY, seules les séances communes aux deux marchés sont utilisées.
- Un rendement absent compte pour 0 dans les cumuls de signal. Le jour même, il ne rapporte rien.

**Exécution et coûts**
- Signal et taille sont calculés à la clôture t. L'exposition est prise à la clôture t+1 et rapporte à partir de t+2.
- Coût par côté et par contrat de 10 tonnes : 15 (1 échelon de 10, plus 5 de commission), en $ à New York et en £ à Londres. Il est rapporté à la valeur d'un contrat (10 × prix).
- Coût d'un jour = |variation d'exposition| × coût unitaire. Un jour de passage, la position est fermée sur l'ancien contrat et ouverte sur le nouveau : le coût est (|exposition d'avant| + |exposition d'après|) × coût unitaire.
- Le prix qui sert à rapporter le coût à la valeur d'un contrat est le dernier prix connu du contrat détenu. Il ne sert qu'à ce calcul.
- Les montants restent en monnaie locale : le rendement d'un future de Londres est pris en £, sans couverture de change.

**Signaux**
- Tendance T_L : signe du rendement cumulé de la série négociable sur les L séances jusqu'à t.
- Carry C1 : on compare le prix du contrat détenu (1er) à celui du contrat suivant de la table (2e), le même jour. Signal +1 si 1er > 2e (backwardation), −1 sinon. La pente annualisée est enregistrée pour l'outil, avec l'écart entre leurs derniers jours de cotation. Si l'un des deux prix manque, le signal de la veille est gardé.
- L-NY : Londres en $/t = prix du contrat détenu × GBPUSD. Écart = log(Londres $) − log(New York). Le score z utilise la moyenne et l'écart-type des 250 séances communes strictement passées.
  - Si z > 2 : position −1 sur l'écart, c'est-à-dire Londres vendu et New York acheté.
  - Si z < −2 : position +1.
  - Sortie quand z repasse 0.
  - Rendement de l'écart = rendement de Londres − rendement de New York, chacun en monnaie locale. Le coût est compté sur les deux jambes.
- Fréquence de révision : pour la tendance longue et le carry, signal et taille ne sont révisés que toutes les 5 séances, à partir de la première séance de la période d'essai.

**Taille**
- σ̂ (HAR à 20 séances) est calculé sur les rendements de la série négociable de chaque marché, avec les variables de volatilité à 5, 20 et 60 séances.
- Le HAR est réestimé le 1er janvier de chaque année, sur les seules dates dont la cible (les 20 séances suivantes) est entièrement connue avant cette date.
- Pour L-NY, σ̂ est le HAR appliqué au rendement de l'écart.
- Contrôle : volatilité réalisée des 60 dernières séances.

**Stop (variante)**
- Étendue vraie de chaque jour, en % du cours de la veille, calculée sur le contrat détenu. Moyenne sur 20 séances.
- Le niveau suit le plus haut (position acheteuse) ou le plus bas (position vendeuse) de l'indice de la série négociable depuis l'entrée. Le stop est à 3 étendues moyennes, en %, de ce niveau.
- Une fois le stop touché à la clôture t, la position revient à 0 à t+1, et y reste tant que le signe du signal ne change pas.
- L-NY n'a pas de stop : le texte du point 15.4 vise des prix, pas un écart.

**Références et comparaisons**
- R1 est acheteur permanent avec la même règle de taille que la stratégie comparée, sans stop, avec les mêmes coûts.
- Pour L-NY, la référence R1 est celle de New York.
- Combinaisons testées : 15 stratégies-marchés (7 stratégies × 2 marchés, plus L-NY) × 2 tailles × 2 stops × 2 coûts.
- Bootstrap par blocs mobiles de 60 séances, 2 000 tirages, graine 42, mêmes blocs pour la stratégie et R1. On en tire l'écart de Sharpe et l'intervalle à 99 %.
- La valeur p unilatérale est la part des tirages où l'écart est inférieur ou égal à 0. Benjamini-Hochberg à 5 % est appliqué sur toutes les combinaisons.
- Sharpe dégonflé : il utilise le nombre de combinaisons, la variance de leurs Sharpe, l'asymétrie et l'aplatissement des rendements.
- Les cinq conditions du point 15.7 sont jugées sur la version taille HAR. Elles sont données avec et sans stop ; la condition 3 utilise la même combinaison avec coûts doublés.

**Mesures**
- Rendements annualisés sur 252 séances.
- Perte maximale sur la valeur composée.
- Pire mois : somme des rendements du mois civil.
- Part des séances gagnantes : parmi les séances où une position est détenue.
- Durée moyenne de détention : longueur moyenne des suites de séances de même signe non nul.
- Rotation annuelle : somme des |variations d'exposition| par an.

## 18. Benchmark de la courbe des futures (point 14) — règles écrites le 2026-12-09, avant calcul, à valider par l'utilisatrice

**Question.** Le prix à terme coté aujourd'hui prévoit-il le prix futur mieux que la marche aléatoire ? C'est le benchmark « courbe des futures » prévu au point 14, resté non disponible jusqu'à l'export Bloomberg.

**Cible.** Le prix du contrat de tête, à New York (CC1) et à Londres (QC1), tous deux issus de Bloomberg, à t+h séances, pour h = 1, 5, 20, 60 et 120. On note r = log(P(t+h)) − log(P(t)). Pour New York, la même mesure est aussi calculée avec CC=F de Yahoo comme cible, par cohérence avec le point 14.

**Prévision par la courbe (aucun paramètre, rien à estimer).**
- Le contrat de tête à une date d est le premier contrat dont le dernier jour de cotation est ≥ d. C'est la règle du générique Bloomberg ; elle est vérifiée sur l'historique avant calcul.
- À la date t, on repère le contrat qui sera en tête à la date t+h. Comme le calendrier des séances futures n'est pas connu à t, on compte h jours ouvrés après t.
- Prévision : r̂ = log(prix de ce contrat à t) − log(P(t)). Si ce prix manque à t, la prévision manque aussi, et la date est retirée des deux côtés de la comparaison.
- Lecture : quand la courbe est en contango, elle annonce une hausse du prix de tête ; en backwardation, une baisse.

**Référence.** Marche aléatoire : r̂ = 0.

**Période.** 2010-2026, comme au point 14, avec deux sous-périodes : calme (2010-2023) et crise (2024-2026). La dernière cible connue fixe la fin de l'échantillon.

**Mesures.**
- RMSE du log-rendement (mesure principale).
- Biais moyen (rendement observé − prévu). Un biais non nul indique une prime de risque.
- Part des signes justes, sur les dates où r̂ ≠ 0.

**Inférence (identique au point 14).**
- Écart de RMSE face à la marche aléatoire, bootstrap par blocs de max(20, h) séances, 2 000 tirages, graine 42, intervalle à 99 %.
- Benjamini-Hochberg à 5 % sur les 10 comparaisons principales (2 marchés × 5 horizons, cibles Bloomberg).
- La courbe n'est dite meilleure que la marche aléatoire que si les deux critères sont remplis.

**Ce que ce point ne fait pas.** Il n'ajoute pas les variables de la courbe aux modèles de la phase 2. Ce serait une autre expérience, avec ses propres règles écrites avant calcul.

## 19. Refonte : LASSO puis régression linéaire — règles écrites le 2026-12-17, avant le premier calcul

Demandée par l'utilisatrice le 2026-12-17. Cette méthode **remplace** le Gradient Boosting dans la présentation principale. Les points 1 à 18 et leurs résultats restent intacts, comme historique. La refonte est décidée **après** avoir vu les résultats précédents (aucun signal pour les rendements, volatilité prévisible par son passé) : elle n'est donc pas une confirmation indépendante.

**Question.** Quels facteurs économiques, financiers, climatiques, géopolitiques et agricoles expliquent le prix du cacao et aident à le prévoir ?

**Trois objectifs, jamais mélangés.**
- A. Rendement logarithmique futur de CC=F à 1, 5, 20, 60 et 120 séances : LASSO puis OLS.
- B. Sens (hausse ou non) aux mêmes horizons : régression logistique avec pénalité L1, séparée.
- C. Volatilité réalisée future à 5, 20, 60 et 120 séances, en logarithme (toujours positive, effets lus en %) : LASSO puis OLS.

Soit 14 modèles prédictifs. En complément, D : une analyse **contemporaine**, descriptive (voir plus bas).

**Variables candidates.**
- Le dataset compte 328 colonnes : 251 explicatives, 19 cibles, 8 contrôles et 50 séries de robustesse (40 prévisions GEFS, 10 pluies NASA). Seules les 251 colonnes explicatives sont candidates. Les GEFS restent dehors : reconstituées après coup pour 2005-2019, elles n'étaient pas réellement disponibles.
- Ces 251 colonnes donnent 287 variables candidates après transformation (plusieurs fenêtres pour les prix).
- Transformations fixes, identiques pour tous les horizons, calculées sur le passé : variations sur 20 et 60 séances pour les marchés ; anomalies saisonnières à 30 jours pour la NASA et les incendies ; variations sur 21 et 63 séances pour les prix mensuels ; variation annuelle pour FAOSTAT ; niveau et variation sur 20 séances pour la CFTC ; rendements (1, 5, 20, 60, 120) et volatilités (5, 20, 60) passés du cacao.
- Une variable entre dans un pli si au moins 70 % de ses valeurs sont présentes dans l'entraînement et si elle n'est pas constante.

**Prétraitement, appris sur l'entraînement seul, à chaque découpe (interne comprise).** Bornes aux centiles 0,5 et 99,5 ; médiane pour les manquants ; centrage-réduction ; parmi deux variables corrélées à plus de 0,95 en valeur absolue, la première dans l'ordre fixe des colonnes est gardée.

**LASSO.** Grille de 60 valeurs de lambda, de lambda max à lambda max/100. Lambda choisi par validation chronologique interne : 5 découpes à fenêtre croissante, écart de h séances, erreur quadratique minimale.

**OLS après LASSO.** Moindres carrés sur les variables retenues, dans les mêmes unités réduites : un coefficient est l'effet d'un écart-type. **C'est le modèle principal** ; le LASSO seul est aussi rapporté. Si rien n'est retenu, la prévision est la moyenne de l'entraînement.

**Validation externe.** Une année de test à la fois, fenêtre croissante, écart de h séances.
- Développement : 2010-2021.
- **Période finale : 2022 au 2026-11-03.** Elle n'est lue qu'une fois, avec ces règles. Elle n'est pas vierge au sens strict, car les modèles précédents y ont déjà été évalués.

**Benchmarks.**
- A : marche aléatoire (rendement nul) et moyenne historique.
- B : fréquence historique des hausses.
- C : moyenne historique, volatilité passée sur h séances, et HAR (OLS sur les volatilités à 5, 20 et 60 séances).

**Mesures.** A et C : RMSE (principale), MAE, R² hors échantillon face à chaque benchmark. B : perte logarithmique (principale), AUC, exactitude équilibrée.

**Critère de réussite.** Sur la période finale, battre **tous** ses benchmarks : valeur p unilatérale par bootstrap de blocs de max(20, h) séances, 2 000 tirages, graine 42 ; on garde la plus grande valeur p parmi les benchmarks. Correction de Holm à 5 % sur les 14 modèles. Il faut aussi un gain positif en développement. Sinon, le modèle n'est pas dit performant.

**Stabilité.** Fréquence de sélection et constance du signe sur les plis où la variable est candidate (17 au plus, 8 au moins pour être jugée) : les séries qui commencent plus tard ne sont ainsi ni avantagées ni exclues d'office. **Seuil de bruit** : même procédure avec la cible décalée circulairement (50 décalages aléatoires d'au moins 504 séances), ce qui garde l'autocorrélation mais casse le lien. Le seuil d'une variable est le 95e centile de sa fréquence placebo.

**Inférence.**
- Exploratoire : OLS sur tout l'échantillon après sélection sur ce même échantillon, erreurs de Newey-West (h retards, 5 au moins). Ces valeurs p sont **trop optimistes** et présentées comme telles.
- Valide après sélection : sélection jusqu'à fin 2015, écart de h séances, puis OLS sur 2016-2026. Student à (n/h − k − 1) degrés de liberté, n/h étant le nombre de fenêtres indépendantes ; s'il y a moins de 10 degrés de liberté, la valeur p n'est pas donnée. Benjamini-Hochberg à 5 % par modèle.

**Résultat « robuste » pour une variable** si les quatre conditions sont remplies : fréquence ≥ 80 % ; fréquence au-dessus de son seuil de bruit ; même signe dans au moins 90 % des sélections ; significative en inférence valide après correction. Sinon « exploratoire ».

**Familles.** Comparaison par **taux de sélection par variable candidate**, pas par nombre brut, car le climat compte bien plus de variables que les autres.

**D. Analyse contemporaine (explication, pas prévision).** Rendement du cacao sur 20 séances, observations sans chevauchement, expliqué par les variations des facteurs sur la même période. Le passé du cacao est exclu des variables. Même LASSO puis OLS, même inférence par découpage. Une association contemporaine n'est ni une prévision ni une cause ; les positions CFTC réagissent elles-mêmes au prix.

**Robustesse, A et C.** (1) lambda à un écart-type du minimum ; (2) fenêtre glissante de 10 ans ; (3) rendements réellement négociables (Bloomberg, point 16) comme cible ; (4) sans le passé du cacao parmi les candidates. Présentées à côté du résultat principal, sans jamais le remplacer.

**Interdits.** Aucun réglage ne change après lecture des résultats. Une erreur de code est corrigée et signalée dans le carnet. Un résultat négatif est publié tel quel.

## 20. Stabilité par groupe de variables corrélées — règles écrites le 2026-12-17, après les résultats du point 19, avant ce calcul

Demandé par l'utilisatrice : entre des variables corrélées, le LASSO peut en choisir une plutôt qu'une autre de façon arbitraire. La fréquence par variable du point 19 peut alors sous-estimer un facteur partagé entre plusieurs variables proches. De plus, les 17 fenêtres croissantes du point 19 se recouvrent beaucoup, ce qui peut surestimer la stabilité. Analyse **complémentaire et exploratoire** : elle ne change ni les modèles, ni les décisions, ni la définition de « robuste » du point 19.

- **Groupes.** Classification hiérarchique à lien complet sur 1 − |corrélation| entre variables candidates, sans utiliser aucune cible. Seuil principal : |corrélation| ≥ 0,7 entre tous les membres d'un groupe. Sensibilité : 0,5.
- **Fréquence d'un groupe.** Part des années de test où au moins un membre est retenu, parmi les années où au moins un membre est candidat (8 au moins).
- **Deux jeux de fenêtres.** Croissantes (point 19) et glissantes de 10 ans (2 520 séances), qui se recouvrent moins.
- **Seuil de bruit.** Mêmes 50 décalages circulaires de la cible qu'au point 19, 95e centile de la fréquence du groupe. Un grand groupe a plus de chances d'être retenu par hasard : ce seuil en tient compte.
- **Groupe stable** : fréquence ≥ 80 % et au-dessus du seuil de bruit, dans les deux jeux de fenêtres.
- **Cibles.** Rendements (1, 5, 20, 60, 120) et volatilité (5, 20, 60, 120), séparément.

**Test de puissance (ajouté le même jour, après un premier essai de 20 tirages sur une seule variable).** But : savoir quelle taille de signal le moteur peut détecter. Les vraies variables sont gardées ; seule la cible est **simulée** : un effet linéaire connu d'une variable tirée au hasard, plus un bruit à moyenne mobile de h séances, qui imite le chevauchement des cibles. R² vrai de 1, 2, 5, 10 et 20 %, horizons 5, 20 et 60, 200 tirages, graine 42, entraînement jusqu'à fin 2021 et test sur 2022-2026. Mesures : part des tirages où la variable (ou un membre de son groupe à 0,7) est retenue, et part où l'erreur est plus faible que celle de la moyenne historique. Ces cibles simulées ne servent qu'à tester la méthode et ne sont jamais présentées comme des données du cacao.

## 21. Feuille de route V2, phase 1 : règles sur les données — écrites le 2026-12-17, avant tout modèle V2

L'audit (`rapports_v2/phase_1_audit_donnees.md`) ne calcule aucune prévision. Les règles ci-dessous s'appliquent aux phases suivantes. Les résultats des points 10 à 20 restent tels quels et servent de base de comparaison.

- **Deux dates par valeur** : jour observé et jour de publication (`src/cacao/pit.py`). Une séance ne voit que ce qui a été publié strictement avant elle, dans l'édition connue ce jour-là.
- **CFTC** : publication le 3e jour ouvré fédéral après le rapport, sauf les retards officiels listés dans `config/cftc_publications_retardees.csv`. Quand la CFTC n'a donné qu'une semaine, la fin de cette semaine est retenue. Le dataset de référence garde l'ancien délai (mardi + 3 jours) et n'est pas réécrit.
- **ICCO** : seules les valeurs de l'édition publiée sont utilisées, à la plus tardive des deux dates (imprimée ou mise en ligne). Les valeurs révisées après coup sont interdites dans une prévision. Les trimestres sans communiqué restent vides.
- **ECA** : disponible 25 jours après la fin du trimestre (marge prudente). Valeurs actuelles et non premières éditions : à signaler à chaque usage.
- **Exclus, faute de source vérifiable ou de droit d'usage** : arrivages aux ports, primes physiques, stocks certifiés ICE, broyages d'Asie et d'Amérique du Nord. Ils n'entreront que si un fichier daté et utilisable est trouvé.
- **Contrat** : CC=F reste la cible principale, pour rester comparable à la base LASSO + OLS. Chaque résultat V2 sur les rendements est aussi donné sur la série négociable. La série ajustée par différence n'est jamais utilisée pour des rendements.
- **Données vraiment neuves** : la période 2022–2026 a déjà été évaluée plusieurs fois et n'est plus un test vierge. Seules les séances postérieures au gel des règles de chaque phase le sont. Les deux seront présentées séparément.

## 22. V2, phase 2 : modèles autorégressifs et de volatilité — règles écrites le 2026-12-17, avant le premier calcul

**Question.** Des modèles simples et classiques font-ils mieux que les benchmarks, et mieux que LASSO + OLS ?

**Ce qui était déjà connu en écrivant ces règles.** Aucun modèle ne bat ses benchmarks au point 19 ; la volatilité passée est informative ; la courbe des futures prévoit surtout les changements d'échéance (point 18). La période 2022-2026 a déjà servi. Cette phase est donc une **comparaison**, pas un test vierge.

**Cibles et validation : identiques au point 19**, pour rester comparables. Rendement logarithmique de CC=F et logarithme de la volatilité réalisée, à 5, 20, 60 et 120 séances. Une année de test à la fois, fenêtre croissante, écart de h séances. Développement 2010-2021, période finale 2022 au 2026-11-03. Prévision directe à chaque horizon.

**Rendements.**
- Benchmarks : marche aléatoire, moyenne historique.
- **AR** : rendement futur expliqué par les p derniers rendements quotidiens, p parmi 1, 2, 5, 10, 20, choisi par validation chronologique interne (5 découpes, écart de h).
- **ARX** : mêmes retards, plus trois variables fixées d'avance : pente de la courbe, log(contrat 3 / contrat 1) ; position nette des fonds (CFTC, calendrier corrigé du point 21) ; variation du dollar sur 20 séances.

**Volatilité.**
- Benchmarks : moyenne historique, volatilité passée sur h séances, HAR actuel (point 19), gardé tel quel.
- **HAR-RV** : OLS sur le logarithme de la volatilité de Parkinson moyenne sur 1, 5 et 22 séances. Elle vient des plus hauts et plus bas du deuxième contrat (Bloomberg), moins touché par l'échéance. Ceux de Yahoo sont écartés : la clôture sort de leur fourchette dans 11 % des séances.
- **HAR-RV-X** : HAR-RV, plus trois variables fixées d'avance : log de la volatilité implicite à 30 jours ; pente de la courbe ; rendement sur 20 séances. Une valeur manquante est remplacée par la dernière connue, 10 séances au plus ; au-delà, la prévision du HAR-RV est utilisée.
- **GARCH(1,1)** et **EGARCH(1,1,1)**, rendements quotidiens, loi de Student, moyenne constante, paramètres estimés sur l'entraînement seul puis filtrés jour par jour. Variance moyenne prévue sur h séances ; pour l'EGARCH, espérance du logarithme de la variance, calculée exactement. Une constante, apprise sur l'entraînement, corrige le biais, car la cible est un logarithme.

**Critère de réussite, inchangé.** Battre tous les benchmarks sur la période finale : plus grande valeur p unilatérale par bootstrap de blocs de max(20, h) séances, 2 000 tirages, graine 42 ; Holm à 5 % sur les **24 modèles** de cette phase (8 de rendement, 16 de volatilité) ; gain positif en développement.

**Compléments, sans effet sur la décision.**
- Test de Diebold-Mariano (correction de Harvey, Leybourne et Newbold, h − 1 retards) face au benchmark à l'erreur finale la plus faible.
- Model Confidence Set à 90 % sur la période finale, avec LASSO + OLS et tous les benchmarks.
- MAE ; pour les rendements, part des signes justes, comparée à celle de « toujours en hausse ».
- Intervalles à 80 % et 95 % : quantiles des erreurs hors échantillon des années précédentes, connues à la date de prévision (3 ans au moins). Couverture mesurée.
- Période calme (2010-2023) et crise (2024-2026), découpage descriptif fait après coup.

**Robustesse.** Mêmes modèles sur la série négociable (point 16), cible et retards compris.

**Interdits.** Aucun réglage, variable ou retard ajouté après lecture des résultats. Elastic Net, GAM et modèles à régimes relèvent des phases suivantes. Un résultat négatif est publié tel quel.

## 23. V2, phase 3 : régimes de marché et ruptures — règles écrites le 2026-12-17, avant le premier calcul

**Questions.** (1) Le marché du cacao a-t-il des régimes distincts ? (2) Les reconnaît-on en temps réel, ou seulement après coup ? (3) Aident-ils à prévoir ?

**Ce qui était déjà connu en écrivant ces règles.** La volatilité est bien plus haute depuis 2024. En phase 2, le HAR-RV-X bat le HAR surtout en crise et perd en période calme. Le modèle « mélange » ci-dessous vient de cette observation, faite sur la période finale : son résultat ne sera pas une confirmation indépendante.

**Modèle de régime.** Rendements quotidiens de CC=F, moyenne commune, une volatilité par régime, loi de Student commune, chaîne de Markov. Maximum de vraisemblance avec plusieurs départs fixes. Régimes rangés par volatilité croissante.
- **Deux ou trois régimes ?** Trois seulement si, sur 2010-2021, le modèle à trois fait mieux sur **deux** critères : BIC sur les données jusqu'à fin 2021, et log-vraisemblance prédictive à une séance, hors échantillon. La période finale ne sert pas à ce choix.
- **Temps réel** : paramètres réestimés au début de chaque année sur le passé seul, puis probabilité **filtrée**, qui n'utilise que les séances jusqu'à t. Régime agité : probabilité du régime le plus volatil au-dessus de 50 %.
- **Après coup** : paramètres de tout l'échantillon et probabilité lissée. Montré seulement pour mesurer ce que le temps réel manque. Jamais utilisé dans une prévision.
- Mesures : part des séances agitées, nombre et durée des épisodes, accord entre temps réel et après coup, retard de détection des épisodes agités d'au moins 20 séances.
- **Classement simple de comparaison** : règle du point 11 C (volatilité à 60 séances au-dessus du 80e centile de son passé strict).

**Ruptures.** Série mensuelle : logarithme de l'écart-type des rendements quotidiens du mois, et rendement moyen quotidien du mois. Ruptures de moyenne par moindres carrés (Bai et Perron, programmation dynamique), 24 mois au moins par segment, 5 ruptures au plus. Nombre choisi par le critère LWZ, plus sévère ; BIC donné pour information. Puis même calcul chaque mois depuis 2010 avec les données du moment : première date où chaque rupture finale est repérée, à 3 mois près.

**Prévision.** Cibles, plis, périodes, benchmarks et critère identiques au point 22. 16 modèles :
- Rendements : **MS-AR**, deux régimes, constante et volatilité propres à chaque régime, un coefficient autorégressif commun ; prévision à h séances par les probabilités de transition.
- Volatilité : **MS-volatilité**, espérance du log de la variance par les probabilités de transition, constante de biais apprise sur l'entraînement, comme pour l'EGARCH.
- Volatilité : **HAR à régimes**, HAR du point 19 avec des coefficients qui dépendent de la probabilité filtrée d'agitation.
- Volatilité : **mélange**, HAR pondéré par la probabilité de calme et HAR-RV-X par la probabilité d'agitation.

Pour la prévision, deux régimes dans tous les cas. Probabilités filtrées avec des paramètres appris sur l'entraînement du pli. Holm à 5 % sur les 16 modèles.

**Compléments, sans effet sur la décision.** Erreurs des modèles des phases 2 et 3 selon le régime **connu à la date de prévision** (filtré, pas après coup). Comparaison descriptive aux modèles de la phase 2. Robustesse sur la série négociable.

**Interdits.** Aucun régime défini avec des données futures dans une prévision. Aucun réglage après lecture des résultats. Une probabilité de régime décrit un état de volatilité, pas la cause d'une crise.

## 24. V2, phase 4 : études d'événements — règles écrites le 2026-12-17, avant le premier calcul

**Questions.** (1) Le prix réagit-il nettement autour d'événements datés ? (2) Les publications trimestrielles de l'ICCO portent-elles une information nouvelle ? (3) Que s'est-il passé pendant les quatre épisodes de la feuille de route, et les modèles y ont-ils tenu ?

**Ce qui était déjà connu.** Les articles consultés pour dater les événements décrivent parfois la réaction du prix (2011, 2019, 2023). Beaucoup d'événements sont connus parce que le prix a bougé. Une réaction nette est donc en partie un effet de sélection : elle ne mesure pas l'effet moyen de ce type d'événement.

**A. Événements nommés.** Liste fermée : `config/evenements_v2.csv`, 13 événements testés. Entrent les faits datés à un jour près par une source consultable. Sont exclus, avec leur motif : un mouvement de prix, et une étape formelle annoncée à l'avance. Aucun ajout ni retrait après lecture des résultats.
- Série : rendements négociables de New York (point 16), sans les sauts d'échéance. Séance 0 : jour de l'événement, ou séance suivante si le marché est fermé ou l'annonce postérieure à la clôture.
- Réaction : rendement cumulé des séances 0 et +1, moins la moyenne des 250 séances qui finissent à −6, divisé par l'écart-type des 60 séances qui finissent à −6, fois √2.
- Valeur p : part des dates ordinaires dont la réaction est au moins aussi forte, en valeur absolue. Dates ordinaires : toutes les séances, sauf celles à 5 séances ou moins d'un événement de la liste ou d'une publication ICCO. Holm à 5 % sur les 13.
- Secondaire, Holm à part : volatilité des séances +2 à +21 rapportée à celle des séances −25 à −6, même méthode.
- Contexte, sans test : rendement des séances −5 à −1 et 0 à +20. Robustesse : série négociable de Londres.

**B. Publications de l'ICCO.** Éditions lues en phase 1. Date : la plus ancienne entre date imprimée et mise en ligne ; édition écartée si elles diffèrent de plus de 3 jours. Fenêtre 0 à +3, pour couvrir cette incertitude. Deux tests, Holm à 5 % :
- réaction absolue moyenne, comparée à 10 000 tirages d'autant de dates ordinaires (graine 42) ;
- corrélation de rang entre la réaction et la révision du solde mondial de la même campagne, en % des broyages ; 10 000 permutations. Signe attendu : négatif. Le test reste bilatéral.

Les broyages européens (ECA) ne sont pas étudiés : leur date dans nos données est un délai prudent, pas une date réelle de publication.

**C. Quatre épisodes**, en années civiles entières pour ne pas choisir de bornes après coup : 2008-2009, 2016-2017, 2020-2021, 2023-2025. Description seulement : rendement, plus forte baisse et plus forte hausse, volatilité, pente de la courbe, position des fonds, solde mondial. Puis erreur des modèles des phases 2 et 3 dans chaque épisode depuis 2010, face aux benchmarks. Aucun test.

**Interprétation.** Coïncidence dans le temps, pas preuve de causalité. Rien ici n'est une prévision : les fenêtres utilisent le futur de l'événement.

## 25. V2, phase 5 : fondamentaux à moyen terme — règles écrites le 2026-12-17, avant le premier calcul

**Questions.** (1) Les fondamentaux connus à la date de prévision aident-ils à prévoir le prix à 3, 6 et 12 mois ? (2) Les révisions de l'ICCO sont-elles prévisibles, et le prix les devance-t-il ?

**Ce qui était déjà connu.** Le prix ne réagit pas nettement aux révisions de l'ICCO (phase 4). La pente de la courbe a servi aux points 18 et 22. Les grands mouvements de 2016-2017 et 2023-2024 vont dans le sens du solde mondial : un lien apparent en fin de période ne sera donc pas une surprise.

**A. Prévision mensuelle.** Une prévision par mois, après la clôture de la dernière séance du mois.
- Cible : rendement logarithmique cumulé de la série négociable de New York sur 3, 6 et 12 mois. Série choisie parce que les sauts d'échéance s'accumulent à ces horizons. Robustesse : CC=F.
- Variables, chacune dans sa dernière édition publiée strictement avant la séance, et ignorée si l'édition a plus de 400 jours :
  - solde mondial de l'ICCO, en % des broyages ;
  - écart à la valeur : résidu de la régression du log du prix sur le log du ratio stocks/broyages, réestimée chaque mois sur le passé ;
  - pluie : anomalie CHIRPS sur 6 mois, moyenne de la Côte d'Ivoire et du Ghana ;
  - ONI (El Niño) ;
  - pente de la courbe (log du contrat 3 sur le contrat 1), indicateur de rareté.
- Quatre modèles : régression simple sur le **solde**, sur l'**écart à la valeur**, sur la **pente**, et **combinaison** : moyenne simple des prévisions des cinq régressions à une variable. Pas de modèle à cinq variables : l'échantillon est trop petit.
- Chaque mois, entraînement sur les mois dont la cible est déjà connue, 36 au moins. Variable manquante : prévision de la moyenne historique.
- Tests de janvier 2012 à décembre 2021 (développement), puis depuis janvier 2022 (période finale, déjà consultée).
- Réussite : battre la marche aléatoire et la moyenne historique en période finale (plus grande valeur p, blocs de max(6, h) mois, 2 000 tirages, graine 42), Holm à 5 % sur 12 modèles, gain positif en développement.

**B. Révisions de l'ICCO.** Révisions du solde d'une même campagne, en % des broyages. Deux corrélations de rang, 10 000 permutations, Holm à 5 % : avec la révision précédente de la même campagne ; avec le rendement de la série négociable entre les deux éditions, jusqu'à 5 séances avant la publication. Signe attendu pour le prix : négatif.

**Exclus.** Broyages européens : séries depuis 2016 seulement, en valeurs révisées. FAO : annuel, publié avec plus d'un an de retard. Arrivages, primes et stocks certifiés : pas de source utilisable.

**Limite connue d'avance.** À 12 mois, la période finale contient moins de 4 fenêtres indépendantes. Un échec ne prouvera pas que les fondamentaux sont inutiles ; une réussite serait fragile.

## 26. V2, phase 6 : modèle hybride — règles écrites le 2026-12-17, avant le premier calcul

**Écart assumé à la feuille de route.** Elle réserve l'hybride à des modèles déjà validés séparément. Aucun ne l'est (points 19, 22, 23 et 25). Cette phase est faite à la demande de l'utilisatrice et reste **exploratoire** : même une réussite demanderait une confirmation sur des données nouvelles.

**Question.** Combiner des modèles qui échouent seuls donne-t-il une prévision meilleure que les benchmarks ?

**Ce qui était déjà connu.** Tous les scores individuels en période finale, dont l'avantage du HAR-RV-X en 2023-2025. Pour ne pas s'en servir, aucun modèle n'est choisi ni retiré : tous entrent.

**Membres.** Prévisions hors échantillon déjà enregistrées, sans réestimation. Cibles et horizons du point 22.
- Rendements : marche aléatoire, moyenne, AR, ARX, LASSO + OLS, MS-AR ; à 60 et 120 séances, aussi la combinaison de fondamentaux à 3 et 6 mois (dernière prévision de fin de mois).
- Volatilité : moyenne, volatilité passée, HAR, HAR-RV, HAR-RV-X, GARCH, EGARCH, LASSO + OLS, MS-volatilité, HAR à régimes. Le mélange de la phase 3 est exclu : c'est déjà une combinaison.

**Trois hybrides.**
- **Moyenne simple** des membres.
- **Erreur inverse** : poids proportionnels à l'inverse de l'erreur quadratique passée.
- **Poids optimaux** : poids positifs, de somme 1, qui minimisent l'erreur quadratique passée.

Poids recalculés au début de chaque année, sur les seules prévisions dont la cible est entièrement connue, depuis 2010. Un membre entre quand il a au moins 700 prévisions passées. Première année évaluée : 2013.

**Réussite.** Critère du point 22 : développement 2013-2021, période finale depuis 2022, Holm à 5 % sur 24 modèles.

**Compléments, sans effet sur la décision.** Poids par année ; comparaison au meilleur membre, connu seulement après coup ; résultats par épisode du point 24 ; robustesse sur la série négociable. Aucun autre schéma de poids ne sera essayé après lecture des résultats.

**Précision du 2026-12-17, avant tout résultat.** Seuil d'entrée d'un membre abaissé de 700 à 600 prévisions passées : à 120 séances, 700 rendait impossible l'évaluation dès 2013. Le premier lancement s'est arrêté sur ce point sans rien afficher.

## 27. V2, phase 7 : reconstruction du prix et site — règles écrites le 2026-12-17, avant le premier calcul

**Fourchettes de prix.** En phase 2, les intervalles tirés des erreurs passées étaient trop étroits en crise. Le site montre donc des intervalles **liés à la volatilité prévue** :
- centre : marche aléatoire, aucun modèle de rendement ne l'ayant battue ;
- échelle : prévision du HAR du point 19 au même horizon, multipliée par √(h/252) ;
- bornes à 80 % et 95 % : centiles des rendements passés divisés par cette échelle, années de test antérieures seulement, 3 ans au moins.

La couverture mesurée est affichée à côté, avec celle de l'ancienne méthode, quel que soit le résultat. Score d'intervalle de Winkler donné pour comparer. Aucun réglage après lecture.

**Reconstruction du prix.** À chaque horizon (5, 20, 60, 120 séances), quatre éléments distincts : prix observé ; prévision LASSO + OLS hors échantillon ; ajustement du même modèle sur tout l'échantillon, toujours nommé « ajusté après coup, pas une prévision » ; fourchette. À partir de la dernière séance, seules la prévision et la fourchette continuent.

**Données publiées.** Aucune série quotidienne dérivée de Bloomberg : HAR-RV, HAR-RV-X, mélange, hybrides et série négociable n'apparaissent qu'en scores agrégés. Les réactions en rendement de la phase 4 restent hors dépôt ; seuls les scores réduits et les valeurs p sont publiés.

**Mise en ligne.** Aucune sans l'accord explicite de l'utilisatrice, après relecture.
