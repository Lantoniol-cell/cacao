# Phase 1 — Audit du dépôt et des données

2026-12-17. Aucun modèle n'a été entraîné dans cette phase. Les données brutes, le dataset de référence et les résultats LASSO + OLS n'ont pas été modifiés.

## Conclusion

1. **Le dataset est globalement bien daté, avec une erreur réelle.** Les positions CFTC étaient utilisées trop tôt pendant les fermetures de l'administration américaine et l'incident ION de 2023 : 241 séances sur 5 489 (4,4 %), dont 8,6 % des séances de 2022-2026.
2. **Un vrai fondamental daté existe.** Les communiqués trimestriels de l'ICCO donnent production, broyages, stocks et ratio stocks/broyages tels que publiés à l'époque : 66 éditions lues, de 2007 à 2026.
3. **Utiliser les chiffres révisés serait tricher.** Dans 5 campagnes sur 15, le solde mondial a changé de signe entre la première et la dernière estimation.
4. **CC=F n'est pas un rendement réalisable.** En 2024, il fait 43 points de log de moins que la série négociable.
5. **Plusieurs fondamentaux demandés n'ont pas de source utilisable** : arrivages, primes physiques, stocks certifiés.

## Pourquoi cet audit

Une prévision n'a de valeur que si elle n'utilise que l'information connue ce jour-là. Il faut donc distinguer la date observée, la date de publication et les révisions. Il faut aussi savoir si le rendement étudié pouvait être obtenu par un investisseur.

## Ce qui a été construit

| Élément | Fichier |
|---|---|
| Module « point-in-time » : vue à une date, alignement, calendrier CFTC | `src/cacao/pit.py` |
| Retards officiels de la CFTC, avec la source de chaque ligne | `config/cftc_publications_retardees.csv` |
| Collecte ICCO et ECA | `scripts/57_collecter_bilans_icco_eca.py` |
| Audit | `scripts/58_audit_point_in_time.py` |
| Tests | `tests/test_pit.py` (12 tests ; 57 au total, tous réussis) |
| Catalogue des 251 variables en 6 groupes | `outputs/metriques/v2_catalogue.csv` |

Pour reproduire : lancer le script 57 puis le 58, avec `PYTHONPATH=src`.

Contrôle : avec les délais d'origine, le nouveau module redonne exactement les 53 colonnes lentes du dataset (CFTC, Banque mondiale, GPR mensuel, FAOSTAT, ONI).

## Dates de publication

| Nature du délai | Variables | Sources |
|---|---:|---|
| Exact | 19 | Yahoo |
| Documenté par la source | 61 | CHIRPS, GDELT |
| Observé sur l'API en novembre 2026 | 103 | NASA POWER, ERA5, GPR quotidien |
| Hypothèse prudente | 37 | FAOSTAT (1er janvier N+2), ONI (45 jours) |
| Hypothèse à confirmer | 26 | FIRMS, Banque mondiale, Google Trends, GPR mensuel |
| À corriger | 5 | CFTC |

**CFTC.** Le dataset montre jusqu'à 7 rapports d'avance ; le plus long délai réel est de 50 jours. Les années touchées sont surtout 2013 (29 séances), 2019 (46), 2023 (33) et 2025 (61). L'erreur donnait au modèle une information en trop, donc un avantage potentiel ; il n'a pourtant battu aucun benchmark. Les modèles n'ont pas été relancés avec les dates corrigées.

Autres événements relevés dans les annonces de la CFTC : reclassement de positions cacao des non-commerciaux vers les commerciaux en juillet 2013 (rupture de série), et corrections de rapports cacao en 2009, 2010 et 2019. Les premières versions ne sont pas disponibles.

**Révisions.** FAOSTAT, ONI, GPR, Google Trends, FIRMS et NASA POWER sont dans leur dernière édition, pas dans celle connue à l'époque. NASA POWER remplace ses valeurs récentes par MERRA-2 après quelques mois. Ce défaut ne peut pas être corrigé avec les fichiers actuels.

**Manquants.** Après leur première date, les séries sont complètes à plus de 99 %, sauf les incendies, dont le fichier s'arrête fin 2025 (205 séances vides).

## Contrat continu et roulements

Comparaison de CC=F avec la série négociable (Bloomberg, changement de contrat 10 séances avant la notification), sur 5 486 séances. Les rendements négociables ont été recalculés séparément à partir des prix des contrats : aucun écart.

| Horizon | Corrélation des rendements | Signes opposés | Corrélation des log-volatilités |
|---:|---:|---:|---:|
| 1 jour | 0,933 | – | – |
| 5 | 0,948 | 5,4 % | 0,927 |
| 20 | 0,961 | 6,6 % | 0,955 |
| 60 | 0,968 | 7,3 % | 0,975 |
| 120 | 0,961 | 8,2 % | 0,983 |

- La variance quotidienne de CC=F dépasse de 11 % celle de la série négociable, et sa volatilité est supérieure de 5 à 6 % en moyenne.
- Cumul 2005–2026 en log : 1,27 pour CC=F, 0,99 pour la série négociable. L'écart de 2024 va dans l'autre sens : −0,43.
- La série ajustée par différence donne un prix négatif ou nul pour 4 406 séances, jusqu'en 2023. Elle est inutilisable pour des rendements en pourcentage.

## Fondamentaux

| Donnée | Source vérifiée | Historique | Décision |
|---|---|---|---|
| Production, broyages, stocks et ratio mondiaux | Communiqués ICCO | 66 éditions, 2007–2026 ; rien entre mai 2008 et mars 2010, ni entre mars 2010 et avril 2011 | **Retenu** |
| Broyages européens | ECA, tableau du 15/10/2026 | 43 trimestres depuis 2016, valeurs actuelles | **Retenu avec réserve** |
| Structure par terme | Bloomberg, contrats 1 à 6 | Depuis 2005 | **Retenu**, données brutes non publiables |
| Production Côte d'Ivoire et Ghana | FAOSTAT (annuel) ; 13 éditions ICCO | Trop peu d'éditions datées | **Partiel** |
| Arrivages aux ports | Dépêches de presse seulement | Pas de série téléchargeable trouvée | **Exclu** |
| Primes physiques | Valeurs éparses dans les rapports mensuels ICCO, désormais sur abonnement | Pas de série | **Exclu** |
| Stocks certifiés ICE | Page ICE soumise à une clause de confidentialité ; Bloomberg New York depuis 2023 | Trop court, définition incertaine | **Exclu** |
| Broyages Asie et Amérique du Nord | Historique non trouvé | – | **Exclu pour l'instant** |

**Fiabilité de la lecture ICCO.** Les 66 éditions lues sont cohérentes : le ratio recalculé et les variations annuelles publiées concordent avec les valeurs. Chaque communiqué rappelle aussi l'estimation précédente : 43 rappels sur 46 redonnent exactement l'édition d'avant. Les trois exceptions sont une édition manquante (mai 2011), une probable faute de frappe sur les broyages en juin 2018 (4 847 au lieu de 4 487) et un écart de 2 kt en 2026. Six campagnes mal indiquées ou illisibles dans les en-têtes du site (2007 et 2011) ont été corrigées et signalées dans le fichier.

**Révisions ICCO entre la première et la dernière estimation, 15 campagnes.**

| | Révision absolue moyenne |
|---|---:|
| Production | 115 kt |
| Broyages | 85 kt |
| Solde | 99 kt |
| Ratio stocks/broyages | 2,6 points |

Le solde change de signe en 2011/12, 2013/14, 2014/15, 2018/19 et 2019/20.

## Comparaison avec l'existant

| | Base LASSO + OLS | V2 |
|---|---|---|
| Dates | Un délai fixe par source | Date de publication par valeur, éditions successives |
| CFTC | Mardi + 3 jours | Calendrier officiel et retards |
| Bilan mondial | Absent | ICCO, 66 éditions |
| Groupes | 8 familles | 6 groupes, mêmes variables |

## Limites

- **Peu d'observations pour les fondamentaux** : environ 4 éditions ICCO par an, et deux estimations successives se ressemblent beaucoup. Le modèle fondamental aura une puissance faible.
- **L'ICCO ne publie plus la campagne en cours depuis l'été 2025** : ses communiqués d'août 2025 et d'août 2026 disent retenir ces chiffres. La donnée est donc moins utile pour une prévision en direct.
- La plupart des pages ICCO antérieures à 2020 ont été modifiées en avril 2020. La chaîne de rappels rend une altération peu probable, sans la prouver impossible.
- Les dates CFTC de 2013 et de début 2019 sont en partie déduites du calendrier annoncé.
- Internet Archive était hors service le 17/12 : les éditions manquantes et l'ECA avant 2016 restent à chercher.
- **Il n'existe plus de période de test vierge** : 2022–2026 a déjà été évalué plusieurs fois. Seules les séances à venir le seront.

## Sources

- [ICCO, bulletin d'août 2026](https://www.icco.org/august-2026-quarterly-bulletin-of-cocoa-statistics/) ; [ICCO, statistiques](https://www.icco.org/statistics/)
- [ECA, statistiques de broyage](https://www.eurococoa.com/all-about-grind-stats/)
- [CFTC, annonces historiques](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm) ; [communiqué 7864-19](https://www.cftc.gov/PressRoom/PressReleases/7864-19) ; [communiqué 6745-13](https://www.cftc.gov/PressRoom/PressReleases/6745-13)
- [ICE, stocks certifiés de cacao](https://www.ice.com/report/41)
- [NASA POWER, sources](https://power.larc.nasa.gov/docs/methodology/data/sources/)
