"""Pages V3 du site et ajouts V3 aux pages existantes (meme schema que _textes2.py).

P3[nom] = ((titre FR, titre EN), (sous-titre FR, sous-titre EN), [blocs (FR, EN)]).
Les titres de section et le texte redactionnel sont ici ; tuiles, tableaux, graphiques et phrases chiffrees
viennent de _lib3.py (W). Les pages V3 se recalculent a chaque rendu (DYNAMIQUES dans _generer.py).

AJOUTS[nom] = liste d'operations appliquees au texte genere d'une page existante, en francais et en anglais :
  ("debut", bloc)                 juste apres l'en-tete Python de la page ;
  ("fin", bloc)                   a la fin de la page ;
  ("avant", repere, bloc)         avant la ligne de titre `repere` (un titre de section existant) ;
  ("fin_section", repere, bloc)   a la fin de la section qui commence par `repere` ;
Chaque repere est un couple (FR, EN). Un repere introuvable arrete la generation (erreur explicite), pour qu'une
page modifiee depuis ne perde jamais un ajout en silence. Aucun contenu existant n'est supprime.
"""
from _textes import code

DEUX = lambda s: (s, s)  # noqa: E731


def W(expr: str) -> tuple[str, str]:
    """Bloc de code identique dans les deux langues (la langue est fixee par L.langue dans l'en-tete)."""
    return DEUX(code(f"W.{expr}"))


def reponse(fr: str, en: str) -> tuple[str, str]:
    return f"::: {{.reponse}}\n{fr}\n:::\n", f"::: {{.reponse}}\n{en}\n:::\n"


def h2(fr: str, en: str, ident: str) -> tuple[str, str]:
    return f"## {fr} {{#{ident}}}\n", f"## {en} {{#{ident}}}\n"


def h3(fr: str, en: str, ident: str) -> tuple[str, str]:
    return f"### {fr} {{#{ident}}}\n", f"### {en} {{#{ident}}}\n"


def h4(fr: str, en: str, ident: str) -> tuple[str, str]:
    return f"#### {fr} {{#{ident}}}\n", f"#### {en} {{#{ident}}}\n"


def bandeau(fr: str, en: str, classe: str = "", etiquette: tuple[str, str] | None = None) -> tuple[str, str]:
    def un(t, et):
        e = f'[{et}]{{.etiquette}}\n\n' if et else ""
        cl = "".join(f" .{c}" for c in classe.split())
        return f"::: {{.v3-bandeau{cl}}}\n{e}{t}\n:::\n"
    return un(fr, etiquette[0] if etiquette else None), un(en, etiquette[1] if etiquette else None)


P3 = {}

# =========================================================================================== Previsions & Risques
P3["previsions"] = (("Prévisions & Risques", "Forecasts & Risk"),
                    ("Distributions de prix, intervalles et probabilités, sans prétendre connaître la direction",
                     "Price distributions, intervals and probabilities, without claiming to know the direction"), [
    W("fraicheur()"),
    reponse("Le site ne prévoit pas la direction du prix : aucun modèle testé n’y parvient de façon démontrée. Il estime en revanche l’ampleur probable des mouvements, sous forme de distributions, d’intervalles et de probabilités, évaluées sur 2012-2026.",
            "The site does not forecast the direction of the price: no tested model does so in a demonstrated way. It does estimate the likely size of moves, as distributions, intervals and probabilities, evaluated over 2012-2026."),
    h2("Synthèse des prévisions", "Forecast summary", "synthese"),
    W("prev_synthese()"),
    h2("Éventail des prix futurs", "Fan chart of future prices", "eventail"),
    W("prev_eventail()"),
    h2("Distribution des prix futurs", "Distribution of future prices", "distributions"),
    W("prev_distributions()"),
    h2("Risque de forte volatilité dans les 20 prochaines séances", "Risk of high volatility over the next 20 sessions", "volatilite"),
    W("prev_volatilite()"),
    ("""::: {.callout-note collapse="true" appearance="minimal" title="Méthodologie détaillée"}
1. Une régression HAR prévoit le logarithme de la volatilité des 20 prochaines séances à partir des volatilités passées sur 5, 20 et 60 séances.
2. La probabilité de dépasser le seuil vient de la distribution empirique des erreurs passées de cette régression.
3. Validation : chaque année de 2012 à 2026 est prévue avec un modèle estimé sur les années antérieures, en laissant un écart de 20 séances.
4. Décision fixée avant le calcul (protocole figé, empreinte 1e26ebcc) : p corrigée de Holm sous 5 % sur 14 tests, gain positif en 2012-2021, en 2022-2026 et sans 2024-2025, contrôle sur la série publique.
5. Le benchmark de persistance a été ajouté après le résultat (amendement A2), pour vérifier que le gain ne venait pas seulement d’un benchmark trop simple. Il ne pouvait que retirer la conclusion.

**Limites.** L’essentiel du gain vient de 2022-2026, quand la volatilité est restée durablement élevée ; sur 2012-2021, le gain est plus modeste (+20 %). Le seuil est relatif à l’historique : il ne dit pas si la volatilité est « dangereuse ». Aucune catégorie faible, moyenne ou élevée n’est proposée, faute de base statistique pour en fixer les bornes.
:::
""", """::: {.callout-note collapse="true" appearance="minimal" title="Detailed methodology"}
1. A HAR regression forecasts the log of the volatility over the next 20 sessions from past volatilities over 5, 20 and 60 sessions.
2. The probability of exceeding the threshold comes from the empirical distribution of this regression's past errors.
3. Validation: each year from 2012 to 2026 is forecast with a model estimated on earlier years, leaving a 20-session gap.
4. Decision rule set before computation (frozen protocol, hash 1e26ebcc): Holm-corrected p below 5% over 14 tests, positive gain in 2012-2021, 2022-2026 and without 2024-2025, check on the public series.
5. The persistence benchmark was added after the result (amendment A2), to check that the gain did not come only from a benchmark that was too simple. It could only remove the conclusion.

**Limits.** Most of the gain comes from 2022-2026, when volatility stayed high for a long time; over 2012-2021 the gain is more modest (+20%). The threshold is relative to history: it does not say whether volatility is "dangerous". No low, medium or high category is offered, as there is no statistical basis for setting their boundaries.
:::
"""),
    h2("Calculateur de probabilités", "Probability calculator", "calculateur"),
    ("""Choisissez un horizon et un prix cible (ou une variation en pourcentage). Le calculateur sépare deux questions différentes :

- **Le prix à l’échéance** : où sera le prix à la clôture de la dernière séance de l’horizon ?
- **Le prix atteint à un moment quelconque** : le prix touchera-t-il le seuil au moins une fois en cours de route, même s’il revient ensuite ?
""", """Choose a horizon and a target price (or a percentage change). The calculator separates two different questions:

- **The price at the horizon**: where will the price be at the close of the last session of the horizon?
- **The price reached at any time**: will the price touch the level at least once along the way, even if it comes back afterwards?
"""),
    W("prev_calculateur_intro()"),
    bandeau("La probabilité de toucher un seuil vient d’une simulation de séances (clôtures, plus hauts et plus bas). Sa première version surestimait les franchissements ; l’échelle a été corrigée après avoir vu ce résultat (amendement A2 du Risk Engine). La version corrigée est bien calibrée sur le passé (±5 % : 85 % prévu, 86 % observé), mais ce n’est pas une hypothèse confirmée par un test fixé à l’avance.",
            "The probability of touching a level comes from a simulation of sessions (closes, highs and lows). Its first version overstated crossings; the scale was corrected after this result was seen (Risk Engine amendment A2). The corrected version is well calibrated on past data (±5%: 85% forecast, 86% observed), but it is not a hypothesis confirmed by a pre-specified test.",
            classe="alerte", etiquette=("Fonction expérimentale", "Experimental feature")),
    h2("Comparaison des modèles", "Model comparison", "modeles"),
    ("Six façons de prévoir la distribution des rendements ont été comparées hors échantillon (2012-2026), avec le même découpage chronologique. Le CRPS mesure l’écart entre la distribution prévue et ce qui s’est passé : plus il est bas, mieux c’est. La couverture indique la part des rendements tombés dans l’intervalle.\n",
     "Six ways of forecasting the return distribution were compared out of sample (2012-2026), with the same chronological split. The CRPS measures the gap between the forecast distribution and what happened: the lower, the better. Coverage is the share of returns that fell inside the interval.\n"),
    bandeau("Le moteur HAR est correctement calibré : ses intervalles à 80 % et 95 % contiennent à peu près 80 % et 95 % des rendements. Mais il ne fait pas mieux qu’un GARCH(1,1) ou qu’une simple EWMA : les écarts de CRPS restent inférieurs à 0,2 % et aucun n’est significatif (tests P1 à P3). Il ne bat nettement que la distribution historique fixe, un benchmark trop facile.",
            "The HAR engine is well calibrated: its 80% and 95% intervals contain roughly 80% and 95% of returns. But it does no better than a GARCH(1,1) or a simple EWMA: CRPS differences stay below 0.2% and none is significant (tests P1 to P3). It clearly beats only the fixed historical distribution, a benchmark that is too easy."),
    W("prev_modeles()"),
    h2("Limites", "Limits", "limites"),
    ("""- Aucune direction : la distribution est centrée sur le prix du jour. Une probabilité de hausse proche de 50 % n’est pas une prévision, c’est l’absence de prévision.
- Les intervalles supposent que l’avenir ressemble aux erreurs passées du modèle. En 2022-2026, l’intervalle à 95 % à 20 séances n’a couvert que 88 % des cas.
- Les données publiques (Yahoo CC=F) suivent le contrat le plus proche : sauts lors des changements d’échéance (repérés et exclus du calcul de volatilité), plus hauts et plus bas parfois incohérents.
- Le suivi en temps réel ne commence que le 20 décembre 2026 : voir le [suivi prospectif](suivi.qmd).
- Ce n’est pas un conseil d’investissement.
""", """- No direction: the distribution is centred on today's price. A probability of a rise close to 50% is not a forecast; it is the absence of one.
- The intervals assume that the future resembles the model's past errors. In 2022-2026, the 95% interval at 20 sessions covered only 88% of cases.
- The public data (Yahoo CC=F) follow the nearest contract: jumps at contract rolls (detected and excluded from the volatility calculation), and highs and lows that are sometimes inconsistent.
- Real-time tracking only starts on 20 December 2026: see [live forecast tracking](suivi.qmd).
- This is not investment advice.
"""),
    DEUX(code('W.scripts("donnees_prevision.js", "donnees_risque.js")')),
])

# =========================================================================================== Laboratoire
P3["laboratoire"] = (("Laboratoire de recherche", "Research Lab"), ("Une démarche de recherche en cinq programmes : formuler, tester, réviser", "A research approach in five programmes: formulate, test, revise"), [
    reponse("Cinq programmes de recherche, `{python} W.D()['chiffres']['tests']` tests de décision, `{python} W.D()['chiffres']['retenus']` résultats retenus. Tous les résultats retenus portent sur la volatilité ou la dispersion des prix ; aucun ne porte sur leur direction.",
            "Five research programmes, `{python} W.D()['chiffres']['tests']` decision tests, `{python} W.D()['chiffres']['retenus']` retained results. Every retained result concerns price volatility or dispersion; none concerns direction."),
    W("lab_lecture()"),
    h2("L’essentiel en une minute", "The essentials in one minute", "essentiel"),
    W("lab_synthese()"),
    h3("Trois questions à ne pas confondre", "Three questions not to confuse", "trois-questions"),
    W("lab_trois_questions()"),
    h3("Chiffres clés", "Key figures", "chiffres"),
    W("labo_chiffres(detail=False)"),
    h2("La démarche et les résultats en cinq minutes", "The approach and results in five minutes", "demarche"),
    ("Les cinq programmes ne sont pas une accumulation de modèles. Chacun formule une hypothèse, la confronte aux données avec une règle de décision écrite avant le calcul, puis révise : chaque échec a orienté l’étape suivante, et chaque résultat positif a été réexaminé face à des benchmarks plus exigeants.\n",
     "The five programmes are not an accumulation of models. Each one states a hypothesis, confronts it with the data using a decision rule written before computation, then revises: each failure steered the next step, and each positive result was re-examined against tougher benchmarks.\n"),
    h3("Chronologie des recherches", "Research timeline", "chronologie"),
    W("lab_chronologie()"),
    h3("Cartographie de la prévisibilité", "Map of predictability", "cartographie"),
    ("Chaque case résume les tests de décision des cinq programmes pour une cible et un horizon. La lecture est nette : rien sur le sens ni sur le rendement, des résultats sur l’ampleur des mouvements, surtout à court terme.\n",
     "Each cell summarises the five programmes' decision tests for one target and horizon. The picture is clear: nothing on direction or returns, results on the size of moves, mostly in the short term.\n"),
    W("lab_carte()"),
    h3("Les résultats retenus", "The retained results", "retenus"),
    ("`{python} W.D()['chiffres']['retenus']` tests remplissent la règle fixée avant leur calcul. Tous portent sur la volatilité ou la dispersion des prix. Certains ont été nuancés ensuite par un contrôle ou un programme plus exigeant : la page les distingue plutôt que de les cacher.\n",
     "`{python} W.D()['chiffres']['retenus']` tests meet the rule set before they were computed. All concern price volatility or dispersion. Some were later qualified by a check or a more demanding programme: the page separates them rather than hiding them.\n"),
    W("lab_retenus()"),
    W("lab_gains_lab()"),
    h3("Le résultat le plus utile : P7", "The most useful result: P7", "p7"),
    W("lab_p7()"),
    h3("Pourquoi les résultats négatifs comptent", "Why negative results matter", "conclusions"),
    W("lab_negatifs()"),
    ("Les résultats négatifs les plus solides sont ceux qui tiennent avec beaucoup de données et des benchmarks simples : à 1 et 5 séances, plusieurs milliers de prévisions et 18 modèles, dont des réseaux de neurones, ne battent pas « le prix ne bouge pas ». À ces horizons, l’absence d’effet exploitable est bien établie. À 60 et 120 séances, en revanche, il y a trop peu de périodes indépendantes pour exclure un effet modeste.\n",
     "The strongest negative results are those that hold with plenty of data and simple benchmarks: at 1 and 5 sessions, several thousand forecasts and 18 models, including neural networks, do not beat \"the price does not move\". At these horizons the absence of an exploitable effect is well established. At 60 and 120 sessions, by contrast, there are too few independent periods to rule out a modest effect.\n"),
    h2("Lecture approfondie", "In-depth reading", "approfondi"),
    h3("Les cinq programmes en six questions", "The five programmes in six questions", "programmes"),
    ("Cliquez sur un programme pour l’ouvrir. Chacun répond aux mêmes six questions.\n", "Click a programme to open it. Each answers the same six questions.\n"),
    W("lab_programmes()"),
    h3("Tous les tests, par programme", "All tests, by programme", "tests"),
    W("labo_chiffres(tuiles=False)"),
    h3("Explorer toutes les expériences", "Explore all experiments", "explorer"),
    ("Chaque ligne est un test de décision tel qu’il figure dans les fichiers de résultats. « Gain » : amélioration relative de la métrique face au benchmark (négatif : moins bien). Les métriques diffèrent d’un programme à l’autre : ne comparer que des lignes de même cible, horizon et métrique.\n",
     "Each row is a decision test as it appears in the result files. \"Gain\": relative improvement of the metric against the benchmark (negative: worse). Metrics differ between programmes: only compare rows with the same target, horizon and metric.\n"),
    W("labo_explorer()"),
    ("::: {.v3-source}\nStatuts : retenu (règle de décision fixée à l’avance remplie) ; négatif (règle non remplie) ; non robuste (significatif mais tombe lors d’un contrôle prévu) ; remplacé (retenu puis infirmé par un réexamen plus récent) ; non réalisable (données manquantes). Sources : fichiers de décision de chaque programme, copiés en lecture.\n:::\n",
     "::: {.v3-source}\nStatuses: retained (pre-specified decision rule met); negative (rule not met); not robust (significant but falls under a planned check); superseded (retained, then overturned by a more recent re-examination); not feasible (missing data). Sources: each programme's decision files, copied read-only.\n:::\n"),
    h3("Comparaisons homogènes", "Like-for-like comparisons", "comparaisons"),
    ("Les métriques ne sont comparées qu’à cible, horizon, période et benchmark identiques.\n", "Metrics are only compared for the same target, horizon, period and benchmark.\n"),
    h4("Prévision des rendements", "Return forecasting", "cmp-rendement"),
    W('labo_heat("rendement")'),
    ("::: {.v3-source}\nCacao Lab, gain d’erreur 2010-2026 face à la marche aléatoire (prix inchangé), CC=F. Brun : moins bien que la marche aléatoire. Aucun modèle ne fait mieux de façon significative.\n:::\n",
     "::: {.v3-source}\nCacao Lab, error gain 2010-2026 against the random walk (unchanged price), CC=F. Brown: worse than the random walk. No model does significantly better.\n:::\n"),
    h4("Prévision de la direction", "Direction forecasting", "cmp-direction"),
    W("labo_direction()"),
    h4("Prévision de la volatilité", "Volatility forecasting", "cmp-volatilite"),
    W('labo_heat("volatilite")'),
    ("::: {.v3-source}\nCacao Lab, gain d’erreur 2010-2026 face au benchmark le plus dur (HAR ou volatilité passée). Bleu : meilleur que le benchmark ; encadré : retenu après correction de Holm.\n:::\n",
     "::: {.v3-source}\nCacao Lab, error gain 2010-2026 against the hardest benchmark (HAR or past volatility). Blue: better than the benchmark; boxed: retained after Holm correction.\n:::\n"),
    h4("Prévision des distributions", "Distribution forecasting", "cmp-distribution"),
    W("labo_distribution()"),
    h4("Prévision des événements extrêmes", "Extreme-event forecasting", "cmp-extremes"),
    W("labo_extremes()"),
    h3("Rigueur et limites", "Rigour and limits", "rigueur"),
    h4("Corrélation, causalité, prédiction", "Correlation, causation, prediction", "correlation"),
    W("lab_correlation()"),
    h4("Limites statistiques et méthodologiques", "Statistical and methodological limits", "limites"),
    W("lab_limites()"),
    h4("Amendements aux protocoles", "Protocol amendments", "amendements"),
    W("lab_amendements()"),
    h4("Pourquoi un suivi prospectif", "Why live tracking", "prospectif"),
    W("lab_prospectif()"),
    h3("Glossaire", "Glossary", "glossaire"),
    ("Les termes soulignés en pointillés sur cette page renvoient ici ; leur définition s’affiche aussi au survol.\n", "Terms underlined with dots on this page link here; their definition also appears on hover.\n"),
    W("lab_glossaire()"),
    h3("Références", "References", "references"),
    W("lab_references()"),
    DEUX(code('W.scripts("donnees_labo.js", outils=("labo_libelles.js", "labo.js"))')),
])

# =========================================================================================== Suivi prospectif
P3["suivi"] = (("Suivi prospectif", "Live Forecast Tracking"), ("Des prévisions enregistrées avant que le résultat soit connu", "Forecasts recorded before the outcome is known"), [
    W("fraicheur()"),
    reponse("Une prévision n’est vraiment testée que si elle a été publiée avant que le résultat soit connu. Cette page enregistre chaque prévision au moment de son calcul, sans jamais la modifier, puis la compare au prix observé.",
            "A forecast is only truly tested if it was published before the outcome was known. This page records each forecast when it is computed, never alters it, then compares it with the observed price."),
    h2("Registre des prévisions", "Forecast register", "registre"),
    W("suivi_registre()"),
    ("::: {.v3-source}\nHorodatage UTC de l’émission réelle. Statut « prospective » : émise avant l’ouverture de la première séance de l’horizon (4 h 45 à New York). Échéance : estimée tant qu’elle n’est pas atteinte, puis observée. Score : perte quantile moyenne relative au prix de référence (plus bas = meilleur), calculée sur les 9 quantiles enregistrés. Le registre complet est publié avec le site : [registre_v3.csv](v3/donnees/registre_v3.csv).\n:::\n",
     "::: {.v3-source}\nUTC timestamp of the actual issue. \"Prospective\" status: issued before the first session of the horizon opened (4:45 am New York). Horizon date: estimated until reached, then observed. Score: average quantile loss relative to the reference price (lower = better), computed on the 9 recorded quantiles. The full register is published with the site: [registre_v3.csv](../v3/donnees/registre_v3.csv).\n:::\n"),
    h2("Vérification des registres existants", "Audit of existing registers", "audit"),
    ("Les laboratoires ont tenu leurs propres registres. Aucun n’est prospectif au sens strict : tous ont été écrits après l’ouverture de la première séance de leur horizon. Ils sont conservés tels quels et classés ici, sans être comptés dans les performances.\n",
     "The labs kept their own registers. None is prospective in the strict sense: all were written after the first session of their horizon had opened. They are kept as they are and classified here, without being counted in the performance figures.\n"),
    W("suivi_audit()"),
    bandeau("Le cas du prix du 17 décembre 2026 : les deux registres qui partent de ce prix (laboratoire avancé, Risk Engine) ont été calculés le 19 et le 20 décembre, alors que la clôture du 18 décembre (5 658 $/t, +4,4 %) était déjà connue. Leur horizon d’une séance était donc échu à l’émission : ce sont des prévisions rétrospectives, utiles comme démonstration seulement. Le Risk Engine utilisait de plus une copie des prix arrêtée au 17 décembre, qui ne repérait pas le changement d’échéance du 15 décembre.",
            "The case of the 17 December 2026 price: the two registers starting from this price (advanced lab, Risk Engine) were computed on 19 and 20 December, when the 18 December close (5,658 $/t, +4.4%) was already known. Their one-session horizon had therefore expired at issue: they are retrospective forecasts, useful only as demonstrations. The Risk Engine also used a price copy ending on 17 December, which did not detect the 15 December contract roll.",
            classe="alerte"),
    h2("Tableau de bord des performances", "Performance dashboard", "performances"),
    W("suivi_performances()"),
    h2("Mise à jour", "Updating", "automatisation"),
    ("""1. Chaque soir, après la mise à jour des cours par la tâche existante, le moteur calcule les prévisions à 1, 5 et 20 séances à partir de la dernière clôture, avant la construction du site.
2. Les nouvelles lignes sont ajoutées au registre ; une ligne existante n’est jamais réécrite (identifiant unique par date de référence, horizon et modèle).
3. Les prévisions arrivées à échéance sont comparées au prix observé ; les scores et les graphiques sont recalculés.
4. Chaque ligne garde la version du modèle et l’empreinte du code et des données utilisés.
5. Si les cours ne sont plus à jour, le site l’affiche et n’émet pas de nouvelle prévision.
""", """1. Each evening, after the existing task updates prices, the engine computes forecasts at 1, 5 and 20 sessions from the latest close, before the site is built.
2. New rows are appended to the register; an existing row is never rewritten (unique identifier by reference date, horizon and model).
3. Forecasts that have reached their horizon are compared with the observed price; scores and charts are recomputed.
4. Each row keeps the model version and the fingerprint of the code and data used.
5. If prices are no longer up to date, the site says so and issues no new forecast.
"""),
    DEUX(code('W.scripts("donnees_suivi.js", outils=("suivi.js",))')),
])

# =========================================================================================== Anticipations du marche
P3["anticipations"] = (("Anticipations du marché", "Market expectations"), ("Le prix devance-t-il les statistiques et les autres marchés ?", "Does the price lead statistics and other markets?"), [
    reponse("Le prix semble souvent « en avance » sur les statistiques officielles. Mais aucune de ces relations n’a permis de prévoir les rendements de façon fiable une fois les contrôles appliqués.",
            "The price often seems to be \"ahead\" of official statistics. But none of these relations made it possible to forecast returns reliably once the checks were applied."),
    h2("Le prix et les révisions de l’ICCO", "Prices and ICCO revisions", "icco"),
    ("L’ICCO révise chaque trimestre son estimation de la campagne en cours. La question : le prix a-t-il bougé dans le sens de la révision avant qu’elle soit publiée ? On mesure le rendement entre deux éditions et la révision annoncée par la seconde.\n",
     "The ICCO revises its estimate of the current season every quarter. The question: did the price move in the direction of the revision before it was published? We measure the return between two editions and the revision announced by the second.\n"),
    W("antic_icco_resume()"),
    W("antic_icco_details()"),
    bandeau("Il est compatible avec un marché qui apprend l’état de l’offre avant l’ICCO, par d’autres canaux (arrivées aux ports, rapports de terrain). Il ne démontre ni un lien de cause à effet, ni une capacité à prévoir le prix : c’est le prix qui « prévoit » la révision, pas l’inverse, et même cela ne passe plus la correction pour tests multiples dans le dernier réexamen. Le Projet principal (V2) l’avait retenu avec une correction sur 2 tests (p = 0,019) ; le réexamen sur 14 tests prime.",
            "It is consistent with a market that learns about supply before the ICCO does, through other channels (port arrivals, field reports). It demonstrates neither a causal link nor an ability to forecast the price: it is the price that \"forecasts\" the revision, not the other way round, and even that no longer survives the multiple-testing correction in the latest re-examination. The main project (V2) had retained it with a correction over 2 tests (p = 0.019); the re-examination over 14 tests prevails.",
            classe="maj", etiquette=("Ce que dit le résultat", "What the result says")),
    W("antic_icco_graphique()"),
    h2("Les broyages européens", "European grindings", "broyages"),
    W("antic_eca_intro()"),
    W("antic_eca_details()"),
    h2("Londres et New York", "London and New York", "londres"),
    ("Le cacao cote à Londres (en livres, surtout du cacao africain) et à New York (en dollars). Les deux prix évoluent ensemble, avec des écarts liés au change, à l’origine des fèves et aux règles de livraison.\n",
     "Cocoa trades in London (in pounds, mostly African cocoa) and New York (in dollars). The two prices move together, with gaps due to exchange rates, bean origin and delivery rules.\n"),
    W("antic_londres()"),
    ("Pourquoi le signal n’est finalement pas retenu : il disparaît quand on retire les fenêtres de changement d’échéance (p de 0,10 à 0,16, gain négatif sur 2012-2021). L’écart semble donc refléter en partie la mécanique des contrats qui arrivent à échéance à des dates différentes à Londres et à New York, plus qu’une information sur le prix.\n\n::: {.v3-source}\nDonnées Bloomberg sous licence (prix de Londres, série négociable, change) : seuls des résultats agrégés sont publiés, ce qui explique l’absence de graphique des prix de Londres. Le suivi en temps réel de cette piste demanderait une autre source de prix de Londres.\n:::\n",
     "Why the signal is ultimately not retained: it disappears when contract-roll windows are removed (p from 0.10 to 0.16, negative gain over 2012-2021). The spread therefore seems to reflect partly the mechanics of contracts expiring on different dates in London and New York, rather than information about the price.\n\n::: {.v3-source}\nLicensed Bloomberg data (London prices, tradable series, FX): only aggregated results are published, which is why there is no chart of London prices. Tracking this lead in real time would require another source of London prices.\n:::\n"),
    DEUX(code('W.scripts("donnees_risque.js")')),
])


# =========================================================================================== ajouts aux pages existantes
def maj(fr: str, en: str) -> tuple[str, str]:
    """Encadre date (actualisation V3) sur une page existante."""
    return bandeau(fr, en, classe="maj", etiquette=("Actualisation V3, décembre 2026", "V3 update, December 2026"))


AJOUTS = {
    "prevision": [("debut", maj("Les fourchettes de cette page sont figées au 3 novembre 2026 (fin de l’étude V2) : elles servent à juger les modèles sur le passé. Les prévisions à jour, recalculées à partir du dernier cours, sont sur la page [Prévisions & Risques](previsions.qmd).",
                                "The ranges on this page are frozen at 3 November 2026 (end of the V2 study): they are used to judge the models on past data. Up-to-date forecasts, recomputed from the latest price, are on the [Forecasts & Risk](previsions.qmd) page."))],
    "evaluation": [("debut", W("evaluation_maj()"))],
    "regression": [("debut", maj("Les laboratoires suivants (18 modèles d’apprentissage automatique, fondamentaux, climat, satellites) confirment cette conclusion : aucune variable n’annonce le rendement de façon stable. Voir le [laboratoire de recherche](laboratoire.qmd#comparaisons).",
                                 "The later labs (18 machine-learning models, fundamentals, climate, satellites) confirm this conclusion: no variable announces returns in a stable way. See the [research lab](laboratoire.qmd#comparaisons)."))],
    "regimes": [("debut", maj("Le Risk Engine prolonge cette page : la probabilité d’un épisode de forte volatilité dans les 20 prochaines séances est prévue mieux que par la fréquence passée et que par la simple persistance. Voir [Prévisions & Risques](previsions.qmd#volatilite).",
                              "The Risk Engine extends this page: the probability of a high-volatility episode over the next 20 sessions is forecast better than by the past frequency and by simple persistence. See [Forecasts & Risk](previsions.qmd#volatilite)."))],
    "fondamentaux": [
        ("fin_section", ("## Le prix devance-t-il les statistiques", "## Is the price ahead of the statistics"), W("fond_icco_maj()")),
        ("avant", ("## Et le climat", "## What about the climate"),
         (h2("Ce que montrent les laboratoires", "What the labs show", "laboratoires-fondamentaux")[0] +
          "\nTrois laboratoires ont repris la question avec d’autres données et d’autres modèles. Leurs conclusions vont dans le même sens : un facteur économiquement important n’est pas forcément capable de prévoir les rendements futurs, parce que le prix l’intègre déjà quand il est publié.\n\n" +
          code("W.fond_laboratoires()") +
          "\n::: {.v3-source}\nSources : cacao-fundamentals (30 tests), laboratoire avancé (hypothèses H1 à H3), Risk Engine (P8 à P11). Tous les détails sont dans le [laboratoire de recherche](laboratoire.qmd).\n:::\n\n" +
          h2("Climat et satellites", "Climate and satellites", "climat-et-satellites")[0] +
          "\nLe laboratoire avancé a tenté de prévoir les récoltes de Côte d’Ivoire et du Ghana avant leur publication, avec la pluie (CHIRPS), la température, l’humidité du sol et le rayonnement (NASA POWER), et la végétation vue par satellite (MODIS NDVI et EVI), pondérés par les zones de production de cacao (MapSPAM). Les indicateurs sont calculés par saison agricole et datés au moment où ils étaient disponibles.\n\n" +
          code("W.fond_climat()") + "\n" +
          bandeau("Les indices satellitaires mesurent la verdure de la végétation sur un pixel de 250 m à 1 km, pas l’état des cacaoyers : forêt, ombrage et autres cultures s’y mêlent, et les nuages masquent souvent la saison des pluies. Les zones de production sont pondérées par la carte MapSPAM 2010, publiée vers 2019 : elle est appliquée rétroactivement aux années antérieures et périmée pour les années récentes (le cacao s’est étendu vers l’ouest ivoirien). Enfin, seules 18 à 19 campagnes par pays sont évaluées, et les productions ivoiriennes de FAOSTAT s’alignent mal sur les campagnes.", "")[0] +
          "\n::: {.v3-source}\nSource : laboratoire avancé (crop_modeles, crop_ndvi), validation chronologique par saison, 2006-2024 ; limites détaillées dans reports/limites.md du laboratoire.\n:::\n",
          h2("Ce que montrent les laboratoires", "What the labs show", "laboratoires-fondamentaux")[1] +
          "\nThree labs revisited the question with other data and other models. Their conclusions point the same way: an economically important factor is not necessarily able to forecast future returns, because the price already reflects it by the time it is published.\n\n" +
          code("W.fond_laboratoires()") +
          "\n::: {.v3-source}\nSources: cacao-fundamentals (30 tests), advanced lab (hypotheses H1 to H3), Risk Engine (P8 to P11). All details are in the [research lab](laboratoire.qmd).\n:::\n\n" +
          h2("Climat et satellites", "Climate and satellites", "climat-et-satellites")[1] +
          "\nThe advanced lab tried to forecast the Ivorian and Ghanaian harvests before their publication, using rainfall (CHIRPS), temperature, soil moisture and radiation (NASA POWER), and satellite vegetation (MODIS NDVI and EVI), weighted by cocoa production zones (MapSPAM). Indicators are computed by crop season and dated when they became available.\n\n" +
          code("W.fond_climat()") + "\n" +
          bandeau("", "Satellite indices measure the greenness of vegetation over a 250 m to 1 km pixel, not the condition of cocoa trees: forest, shade and other crops mix in, and clouds often mask the rainy season. Production zones are weighted by the MapSPAM 2010 map, published around 2019: it is applied retroactively to earlier years and is outdated for recent ones (cocoa has spread to western Côte d'Ivoire). Finally, only 18 to 19 seasons per country are evaluated, and FAOSTAT's Ivorian production figures align poorly with crop seasons.")[1] +
          "\n::: {.v3-source}\nSource: advanced lab (crop_modeles, crop_ndvi), chronological validation by season, 2006-2024; limits detailed in the lab's reports/limites.md.\n:::\n")),
    ],
    "methode": [("fin", (h2("Méthodes de la V3", "V3 methods", "methodes-v3")[0] + "\n" + code("W.methode_v3()"),
                         h2("Méthodes de la V3", "V3 methods", "methodes-v3")[1] + "\n" + code("W.methode_v3()")))],
}
# pages selection et interpretation : meme encadre que regression
AJOUTS["selection"] = list(AJOUTS["regression"])
AJOUTS["interpretation"] = list(AJOUTS["regression"])

# Audit du 2026-12-21 : cadre economique (etapes 1 et 3 de la demarche), voir _parcours3.py.
AJOUTS["fondamentaux"].insert(0, ("avant", ("## Le solde mondial", "## The world balance"),
                                  (h2("Comment se forme le prix", "How the price is formed", "formation-prix")[0] + "\n" + code("W.formation_prix()"),
                                   h2("Comment se forme le prix", "How the price is formed", "formation-prix")[1] + "\n" + code("W.formation_prix()"))))
AJOUTS.setdefault("donnees", []).append(("avant", ("## Les huit familles", "## The eight families"),
                                         (h2("Les hypothèses économiques", "The economic hypotheses", "hypotheses")[0] + "\n" + code("W.familles_hypotheses()"),
                                          h2("Les hypothèses économiques", "The economic hypotheses", "hypotheses")[1] + "\n" + code("W.familles_hypotheses()"))))

AJOUTS["methode"].insert(0, ("avant", ("## Reproduire", "## Reproduce"),
                             (h2("Protocoles, décisions et références", "Protocols, decisions and references", "documents")[0] + "\n" + code("W.methode_documents()"),
                              h2("Protocoles, décisions et références", "Protocols, decisions and references", "documents")[1] + "\n" + code("W.methode_documents()"))))

# Fil conducteur : place de chaque page dans la demarche (en tete) et etape suivante (en fin), voir _parcours3.py.
for _nom in ["fondamentaux", "historique", "donnees", "selection", "regression", "interpretation", "prevision", "evaluation",
             "regimes", "anticipations", "laboratoire", "previsions", "suivi", "methode"]:
    AJOUTS.setdefault(_nom, [])
    AJOUTS[_nom].append(("debut", W(f"fil('{_nom}')")))
    AJOUTS[_nom].append(("fin", W(f"suite('{_nom}')")))


# =========================================================================================== accueil
from _textes2 import P as _P2  # noqa: E402

_v2 = _P2["index"][2]
_v2_texte = tuple(x.replace("\n## ", "\n#### ").replace("## ", "#### ", 1) for x in _v2[6])
P3["index"] = (("Le prix du cacao : comprendre, prévoir, anticiper", "The price of cocoa: understand, forecast, anticipate"),
               ("Projet de recherche sur les contrats à terme de New York, 2005-2026", "A research project on New York cocoa futures, 2005-2026"), [
    W("fraicheur()"),
    W("acc_reponse()"),
    W("acc_niveaux()"),
    h2("En 30 secondes", "In 30 seconds", "essentiel"),
    W("acc_ambitions()"),
    W("parcours_lecture()"),
    h2("Le marché aujourd’hui", "The market today", "tableau-de-bord"),
    W("acc_marche_note()"),
    W("accueil_tableau_de_bord(conclusions=False)"),
    h2("En 3 minutes", "In 3 minutes", "trois-minutes"),
    h3("Contexte et problématique", "Context and research question", "contexte"),
    W("acc_contexte()"),
    h3("La démarche : cinq programmes", "The approach: five programmes", "programmes"),
    W("acc_programmes()"),
    h3("La démarche en douze étapes", "The approach in twelve steps", "demarche"),
    W("demarche_schema()"),
    h3("Les chiffres clés et leur définition", "Key figures and their definition", "chiffres"),
    W("acc_chiffres()"),
    h3("Les principaux résultats", "The main results", "resultats"),
    W("acc_resultats()"),
    h3("Pourquoi la direction n’a pas pu être prévue", "Why the direction could not be forecast", "direction"),
    W("acc_direction()"),
    h3("Les applications", "Applications", "applications"),
    W("acc_applications()"),
    h2("En profondeur", "In depth", "profondeur"),
    h3("Repères pour lire les chiffres", "Reference points for reading the figures", "reperes"),
    W("acc_reperes()"),
    h3("Limites des conclusions", "Limits of the conclusions", "limites"),
    W("acc_limites()"),
    h3("La première étude (V2) en détail", "The first study (V2) in detail", "etude-v2"),
    ("L’étude V2 (LASSO, régression et modèles économétriques) a posé les bases du projet ; ses résultats s’arrêtent au 3 novembre 2026. Les réponses ci-dessous intègrent les réexamens des laboratoires.\n",
     "The V2 study (LASSO, regression and econometric models) laid the project's foundations; its results stop on 3 November 2026. The answers below include the labs' re-examinations.\n"),
    _v2[2], _v2[3],
    h4("Les réponses en bref", "The answers in brief", "reponses"),
    W("acc_constats()"),
    _v2_texte,
    h3("Plan du site", "Site map", "plan"),
    W("acc_plan()"),
])
