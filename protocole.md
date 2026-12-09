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
