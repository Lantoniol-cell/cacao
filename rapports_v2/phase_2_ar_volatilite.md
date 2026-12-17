# Phase 2 — Modèles autorégressifs et de volatilité

2026-12-17. Règles écrites avant calcul : `protocole.md`, point 22. La base LASSO + OLS n'a pas été modifiée.

## Conclusion

1. **Aucun des 24 modèles ne remplit le critère de réussite.**
2. **Rendements : rien ne bat la marche aléatoire**, à aucun horizon. L'ajout de la courbe, des fonds et du dollar (ARX) fait même pire.
3. **Volatilité : les modèles classiques font mieux que LASSO + OLS** aux quatre horizons, en développement comme en période finale. Face au HAR actuel, le gain n'est pas démontré.
4. **Le gain apparent du HAR-RV-X vient de la crise.** À 20 séances, il bat le HAR 4 années sur 5 depuis 2022, mais une seule année sur 12 avant.
5. **Les intervalles de prévision du rendement sont trop étroits en crise.** Un intervalle annoncé à 80 % n'a contenu le rendement à 5 séances que 63 % du temps depuis 2022.

## Pourquoi ces modèles

Le rendement et la volatilité sont deux problèmes différents. Un modèle autorégressif teste si le passé récent du prix suffit à prévoir la suite. Les modèles HAR et GARCH exploitent un fait bien établi : les périodes agitées se suivent. Ils servent de référence minimale avant les régimes et les fondamentaux.

## Méthode

- Cibles, années de test et écart de h séances identiques au point 19. Développement 2010-2021, période finale 2022 au 2026-11-03.
- Critère : battre tous les benchmarks en période finale, après correction de Holm sur 24 tests, avec un gain positif en développement.
- Code : `src/cacao/series.py`, `scripts/59_phase2_ar_volatilite.py`, `tests/test_series.py`. Pour reproduire : lancer les scripts 57, 58 puis 59.

| Modèle | Contenu |
|---|---|
| AR | 1 à 20 rendements quotidiens passés, nombre choisi sur l'entraînement |
| ARX | AR + pente de la courbe, position des fonds (dates corrigées), dollar |
| HAR-RV | Fourchette quotidienne haut-bas sur 1, 5 et 22 séances |
| HAR-RV-X | HAR-RV + volatilité implicite, pente de la courbe, rendement sur 20 séances |
| GARCH, EGARCH | Rendements quotidiens, loi de Student |

## Rendements, période finale

Gain d'erreur quadratique face à la marche aléatoire (positif = mieux).

| Horizon | AR | ARX | LASSO + OLS |
|---:|---:|---:|---:|
| 5 | −1,4 % | −8,8 % | −0,1 % |
| 20 | −5,5 % | −25,0 % | −0,6 % |
| 60 | −2,1 % | −24,6 % | −6,7 % |
| 120 | −3,1 % | −23,3 % | −38,6 % |

Les signes justes de l'AR et de l'ARX vont de 40 à 50 %, moins que la règle « toujours en hausse » (55 à 59 % sur cette période).

## Volatilité, période finale

Erreur RMSE sur le logarithme de la volatilité (plus bas = mieux).

| Modèle | 5 | 20 | 60 | 120 |
|---|---:|---:|---:|---:|
| Volatilité passée | 0,626 | 0,338 | 0,296 | 0,373 |
| HAR actuel | 0,482 | 0,311 | 0,311 | 0,381 |
| LASSO + OLS | 0,508 | 0,367 | 0,398 | 0,547 |
| HAR-RV | 0,463 | 0,287 | 0,297 | 0,383 |
| HAR-RV-X | **0,456** | **0,271** | 0,291 | 0,390 |
| GARCH | 0,476 | 0,291 | **0,283** | **0,346** |
| EGARCH | 0,476 | 0,299 | 0,301 | 0,368 |

**Pourquoi ces gains ne comptent pas comme une réussite**

| Meilleur modèle | Gain final face au meilleur benchmark | p brute | p après Holm | Gain en développement |
|---|---:|---:|---:|---:|
| HAR-RV-X, 5 séances | +10,6 % | 0,006 | 0,14 | −5,2 % |
| HAR-RV-X, 20 séances | +24,0 % | 0,006 | 0,14 | −18,5 % |
| GARCH, 60 séances | +9,0 % | 0,115 | 1,00 | −8,3 % |
| GARCH, 120 séances | +13,5 % | 0,018 | 0,37 | −10,8 % |

Les deux conditions échouent : la valeur p après correction, et le gain négatif en développement. Le test de Diebold-Mariano donne aussi de petites valeurs p pour le HAR-RV-X (0,001 à 5 séances, 0,019 à 20), mais sans correction pour les 24 essais.

**Model Confidence Set à 90 %.** Pour les rendements, aucun modèle ne se détache de la marche aléatoire. Pour la volatilité, l'ensemble garde les quatre nouveaux modèles à tous les horizons. Il écarte LASSO + OLS et le HAR actuel à 20 et 60 séances. Ce test ne regarde que la période finale : il ne corrige pas l'échec en développement.

## Calme et crise (découpage fait après coup)

| RMSE à 20 séances | 2010-2023 | 2024-2026 |
|---|---:|---:|
| HAR actuel | **0,225** | 0,364 |
| GARCH | 0,230 | 0,338 |
| HAR-RV-X | 0,240 | **0,311** |

Le HAR actuel est le meilleur en période calme, le HAR-RV-X en crise. C'est une piste pour la phase 3, pas une preuve : le découpage est connu après coup. Un modèle à régimes devra reconnaître la crise avec les seules données du jour.

## Série négociable

Aucun modèle ne passe non plus. Le gain du HAR-RV-X baisse nettement : de 10,6 % à 5,4 % à 5 séances, et de 24,0 % à 6,8 % à 20 séances. Une partie du gain dépend donc de la série utilisée, peut-être des changements d'échéance de CC=F. Cette explication n'a pas été testée.

## Intervalles

Part des observations dans l'intervalle annoncé à 80 %, période finale.

| Horizon | Rendement (marche aléatoire) | Volatilité (HAR-RV-X) | Volatilité (GARCH) |
|---:|---:|---:|---:|
| 5 | 63 % | 79 % | 79 % |
| 20 | 60 % | 77 % | 72 % |
| 60 | 43 % | 73 % | 75 % |
| 120 | 32 % | 58 % | 78 % |

Les intervalles sur le rendement supposent que la dispersion future ressemble au passé. En 2010-2023, ils étaient presque justes (83 % à 5 séances). Ils devront dépendre de la volatilité prévue avant d'être montrés sur le site.

## Contrôles

- 67 tests réussis, dont 10 nouveaux. GARCH et EGARCH sont comparés à la bibliothèque `arch`.
- Cibles et HAR identiques au point 19.
- Données remplacées par du bruit après le 30/06/2016 : aucune prévision antérieure ne change, pour tous les modèles.
- Gains recalculés à part : identiques.
- **Une erreur corrigée après le premier passage** : pour 2010 à 120 séances, l'EGARCH a une racine unitaire et la formule divisait par zéro. La somme exacte la remplace. Seul le gain de développement de ce modèle était touché ; aucune décision ne change.

## Limites

- La période 2022-2026 avait déjà servi. Ce n'est pas un test vierge.
- À 120 séances, il n'y a que 9 fenêtres indépendantes en période finale.
- Le point 18 avait déjà montré que la courbe contient de l'information sur les échéances. Le choix de cette variable n'est donc pas entièrement neuf.
- Le HAR-RV-X utilise des données Bloomberg sous licence : ses prévisions quotidiennes ne peuvent pas être publiées.
