"""Fil conducteur du site : la demarche en douze etapes, une fiche de lecture par page et l'etape suivante.

Importe a la fin de _lib3.py. Les fiches resument le contenu des pages tel qu'audite le 2026-12-21 ; les chiffres
cites viennent des pages elles-memes (fichiers de resultats). Aucune fiche n'ajoute de resultat.
"""
from _lib3 import H, T

# Les douze etapes de la demarche et la page principale de chacune.
ETAPES = [
    (("Comprendre le marché", "Understand the market"), "fondamentaux"),
    (("Identifier les déterminants", "Identify the drivers"), "historique"),
    (("Formuler des hypothèses", "State hypotheses"), "donnees#hypotheses"),
    (("Collecter les données", "Collect the data"), "donnees"),
    (("Sélectionner les variables", "Select the variables"), "selection"),
    (("Estimer les modèles", "Estimate the models"), "regression"),
    (("Interpréter", "Interpret"), "interpretation"),
    (("Tester la prévision", "Test forecasting"), "evaluation"),
    (("Explorer d’autres méthodes", "Explore other methods"), "laboratoire#chronologie"),
    (("Tirer les leçons des échecs", "Learn from failures"), "laboratoire#conclusions"),
    (("Prévoir en probabilités", "Forecast in probabilities"), "previsions"),
    (("Valider en temps réel", "Validate in real time"), "suivi"),
]

# Page -> etapes couvertes, ordre de lecture conseille.
ORDRE = ["fondamentaux", "historique", "donnees", "selection", "regression", "interpretation", "prevision", "evaluation",
         "regimes", "anticipations", "laboratoire", "previsions", "suivi", "methode"]
ETAPES_PAGE = {"fondamentaux": [1], "historique": [2], "donnees": [3, 4], "selection": [5], "regression": [6], "interpretation": [7],
               "prevision": [8], "evaluation": [8], "regimes": [9], "anticipations": [9], "laboratoire": [9, 10], "previsions": [11],
               "suivi": [12], "methode": []}
TITRES = {"fondamentaux": ("Analyse fondamentale", "Fundamental analysis"), "historique": ("Épisodes et événements", "Episodes and events"),
          "donnees": ("Données", "Data"), "selection": ("Sélection LASSO", "LASSO selection"), "regression": ("Régression", "Regression"),
          "interpretation": ("Interprétation", "Interpretation"), "prevision": ("Prévisions historiques (V2)", "Historical forecasts (V2)"),
          "evaluation": ("Évaluation des modèles", "Model evaluation"), "regimes": ("Régimes", "Regimes"), "anticipations": ("Anticipations du marché", "Market expectations"),
          "laboratoire": ("Laboratoire de recherche", "Research Lab"), "previsions": ("Prévisions & Risques", "Forecasts & Risk"),
          "suivi": ("Suivi prospectif", "Live tracking"), "methode": ("Méthode", "Method")}

Q = [("Question", "Question"), ("Intérêt économique", "Economic relevance"), ("Données", "Data"), ("Méthode", "Method"),
     ("Résultats", "Results"), ("Interprétation", "Interpretation"), ("Limites", "Limits")]

FICHES = {
    "fondamentaux": [
        ("L’offre, la demande et les stocks expliquent-ils le prix, et aident-ils à le prévoir ?", "Do supply, demand and stocks explain the price, and do they help forecast it?"),
        ("C’est l’explication économique classique d’un prix de matière première : un déficit fait baisser les stocks et devrait faire monter le prix.", "It is the classic economic explanation of a commodity price: a deficit draws stocks down and should raise the price."),
        ("Bulletins de l’ICCO relevés édition par édition (production, broyages, stocks, solde), pente de la courbe des futures.", "ICCO bulletins recorded edition by edition (production, grindings, stocks, balance), futures curve slope."),
        ("Lecture descriptive du solde mondial ; prévisions à 3, 6 et 12 mois avec le seul bulletin disponible à chaque date.", "Descriptive reading of the world balance; forecasts at 3, 6 and 12 months with only the bulletin available at each date."),
        ("Les grands épisodes concordent avec le solde (excédent en 2016-2017, déficit en 2023-2024), mais aucun modèle fondamental ne bat un benchmark simple.", "Major episodes match the balance (surplus in 2016-2017, deficit in 2023-2024), but no fundamental model beats a simple benchmark."),
        ("Une information publique, publiée tard, est déjà dans le prix : elle explique après coup sans permettre d’anticiper.", "Public information, published late, is already in the price: it explains after the fact without allowing anticipation."),
        ("Peu de fenêtres indépendantes à 12 mois ; arrivées aux ports et primes physiques absentes ; chiffres FAOSTAT révisés.", "Few independent 12-month windows; port arrivals and physical premiums missing; revised FAOSTAT figures.")],
    "historique": [
        ("Quand le marché a-t-il changé, et les grands événements l’ont-ils fait bouger ?", "When did the market change, and did major events move it?"),
        ("Repérer les ruptures et les chocs aide à formuler des hypothèses sur les déterminants du prix (politiques des pays producteurs, crises, récoltes).", "Spotting breaks and shocks helps formulate hypotheses on price drivers (producer-country policies, crises, harvests)."),
        ("Prix de New York 2005-2026, solde ICCO, 13 événements datés et sourcés, fixés avant le calcul.", "New York prices 2005-2026, ICCO balance, 13 dated and sourced events, set before computation."),
        ("Test de ruptures (Bai-Perron) sur la volatilité et le rendement ; étude d’événements sur deux séances, correction de Holm.", "Break test (Bai-Perron) on volatility and returns; two-session event study, Holm correction."),
        ("Trois ruptures de volatilité (novembre 2012, janvier 2016, février 2024), aucune du rendement moyen ; aucune réaction aux événements significative après correction.", "Three volatility breaks (November 2012, January 2016, February 2024), none in mean returns; no event reaction significant after correction."),
        ("C’est l’agitation du marché qui change durablement, pas sa tendance ; les décisions annoncées ont pu être anticipées.", "It is market turbulence that changes durably, not its trend; announced decisions may have been anticipated."),
        ("Analyse après coup : les ruptures ne sont visibles qu’avec du recul ; quatre épisodes ne font pas une règle.", "Hindsight analysis: breaks are only visible with hindsight; four episodes do not make a rule.")],
    "donnees": [
        ("Quelles hypothèses économiques tester, et avec quelles données disponibles à l’époque ?", "Which economic hypotheses to test, and with which data available at the time?"),
        ("Les huit familles traduisent les canaux par lesquels le climat, l’offre, la demande ou la finance pourraient agir sur le prix.", "The eight families express the channels through which climate, supply, demand or finance could act on the price."),
        ("328 colonnes : 251 séries explicatives (287 variables candidates), 19 cibles, 8 contrôles, 50 séries de robustesse, 2005-2026.", "328 columns: 251 explanatory series (287 candidate variables), 19 targets, 8 controls, 50 robustness series, 2005-2026."),
        ("Chaque donnée n’entre qu’après sa date de publication ; audit des dates, doublons, manquants et changements de contrat.", "Each datum enters only after its publication date; audit of dates, duplicates, missing values and contract rolls."),
        ("Les familles sont très inégales : le climat compte 132 variables candidates, la production 9 ; certaines séries ne sont publiées qu’un an ou deux après les faits (FAOSTAT).", "Families are very unequal: climate has 132 candidate variables, production 9; some series are published only a year or two after the facts (FAOSTAT)."),
        ("Les familles n’ont pas le même nombre de variables : on compare des taux de sélection, pas des nombres bruts.", "Families do not have the same number of variables: selection rates are compared, not raw counts."),
        ("Certaines séries sont révisées (FAOSTAT, El Niño) ; des données utiles n’existent pas en accès public.", "Some series are revised (FAOSTAT, El Niño); some useful data do not exist publicly.")],
    "selection": [
        ("Parmi 287 variables, lesquelles accompagnent durablement le prix, au-delà du hasard ?", "Among 287 variables, which durably go along with the price, beyond chance?"),
        ("Distinguer un vrai déterminant d’une coïncidence statistique est la condition de toute lecture économique.", "Telling a true driver from a statistical coincidence is the condition for any economic reading."),
        ("Les 287 variables candidates ; cibles : rendement, sens et volatilité à 1 à 120 séances.", "The 287 candidate variables; targets: return, direction and volatility at 1 to 120 sessions."),
        ("LASSO relancé chaque année 2010-2026 ; stabilité comparée à un seuil de bruit (cible décalée) ; regroupement des variables jumelles.", "LASSO rerun every year 2010-2026; stability compared with a noise threshold (shifted target); grouping of twin variables."),
        ("Aucune variable stable pour les rendements ; pour la volatilité, seule sa propre valeur passée revient.", "No stable variable for returns; for volatility, only its own past value recurs."),
        ("Le prix ne laisse pas de trace stable dans les données publiques ; la volatilité dépend surtout d’elle-même.", "The price leaves no stable trace in public data; volatility depends mainly on itself."),
        ("Le LASSO choisit parfois au hasard entre variables corrélées ; un effet faible à long horizon peut lui échapper (test de puissance, page Méthode).", "The LASSO sometimes picks at random among correlated variables; a weak long-horizon effect may escape it (power test, Method page).")],
    "regression": [
        ("Quel est l’effet des variables retenues, et le modèle prévoit-il mieux que des références simples ?", "What is the effect of the retained variables, and does the model forecast better than simple benchmarks?"),
        ("Mesurer un effet et sa précision permet de juger s’il est économiquement important et statistiquement fiable.", "Measuring an effect and its precision makes it possible to judge whether it is economically important and statistically reliable."),
        ("Variables du LASSO, sélection sur 2005-2015 et effets mesurés sur 2016-2026 ; période finale 2022-2026.", "LASSO variables, selected on 2005-2015 with effects measured on 2016-2026; final period 2022-2026."),
        ("OLS avec erreurs de Newey-West, correction de Holm ; prévision hors échantillon face à la marche aléatoire, la moyenne et le HAR.", "OLS with Newey-West errors, Holm correction; out-of-sample forecasting against the random walk, the mean and the HAR."),
        ("Bon ajustement du passé, mauvaise prévision : à 120 séances, 55 % des rendements passés « expliqués », mais une erreur hors échantillon supérieure de 36 % à la moyenne.", "Good fit of the past, poor forecasting: at 120 sessions, 55% of past returns “explained”, but an out-of-sample error 36% above the mean."),
        ("C’est la signature du surapprentissage ; seule la volatilité passée a un effet net et stable.", "This is the signature of overfitting; only past volatility has a clear and stable effect."),
        ("Modèles linéaires ; un coefficient ne prouve pas une cause.", "Linear models; a coefficient does not prove a cause.")],
    "interpretation": [
        ("Que disent les résultats sur les mécanismes économiques du marché, et que ne disent-ils pas ?", "What do the results say about the market's economic mechanisms, and what do they not say?"),
        ("Relier les chiffres aux hypothèses de départ : stocks, taux, demande, positions des fonds, climat.", "Link the figures to the starting hypotheses: stocks, rates, demand, fund positions, climate."),
        ("Fréquences de sélection par famille, coefficients valides, analyse sur la même période.", "Selection frequencies by family, valid coefficients, same-period analysis."),
        ("Comparaison de chaque famille au seuil de bruit ; niveaux de preuve (robuste, exploratoire, non démontré).", "Comparison of each family with the noise threshold; levels of evidence (robust, exploratory, not demonstrated)."),
        ("Seule la famille « marchés et finance » dépasse le bruit, de peu, grâce au passé du cacao ; les positions des fonds accompagnent le prix sur la même période.", "Only the “markets and finance” family exceeds noise, barely, thanks to cocoa's own past; fund positions go along with the price over the same period."),
        ("Une information publique peut être déjà dans le prix ; un lien contemporain n’est ni une prévision ni une cause.", "Public information may already be in the price; a contemporaneous link is neither a forecast nor a cause."),
        ("Les explications proposées sont des hypothèses compatibles avec les résultats ; l’étude ne les teste pas.", "The proposed explanations are hypotheses consistent with the results; the study does not test them.")],
    "prevision": [
        ("Qu’auraient annoncé les modèles avec les seules données de l’époque, et leurs fourchettes étaient-elles fiables ?", "What would the models have announced with only the data of the time, and were their ranges reliable?"),
        ("Une prévision n’a de valeur que si elle bat « le prix ne bouge pas » et si son incertitude est honnête.", "A forecast is only valuable if it beats “the price does not move” and if its uncertainty is honest."),
        ("Prévisions hors échantillon du LASSO + OLS et du HAR, figées au 3 novembre 2026.", "Out-of-sample forecasts of LASSO + OLS and the HAR, frozen at 3 November 2026."),
        ("Comparaison prix prévu / observé ; couverture des fourchettes à 80 et 95 %.", "Forecast vs observed price; coverage of 80% and 95% ranges."),
        ("La prévision suit le prix avec retard, sans faire mieux que le prix inchangé ; les fourchettes sont trop étroites pendant la crise, surtout à long horizon.", "The forecast follows the price with a lag, without beating the unchanged price; ranges are too narrow during the crisis, especially at long horizons."),
        ("La ressemblance visuelle n’est pas un succès : la volatilité se prévoit mieux que le prix.", "Visual resemblance is not success: volatility is easier to forecast than the price."),
        ("Page historique : les prévisions à jour sont sur Prévisions & Risques.", "Historical page: up-to-date forecasts are on Forecasts & Risk.")],
    "evaluation": [
        ("Un modèle de l’étude V2 bat-il durablement ses benchmarks ?", "Does any V2 model durably beat its benchmarks?"),
        ("Sans comparaison exigeante, on prend facilement un hasard ou un effet de crise pour une découverte.", "Without a demanding comparison, chance or a crisis effect is easily mistaken for a discovery."),
        ("90 comparaisons modèle × cible × horizon de l’étude V2 ; période finale 2022-2026.", "90 model × target × horizon comparisons of the V2 study; final period 2022-2026."),
        ("Trois conditions : battre tous les benchmarks, p corrigée sous 5 %, gain déjà positif avant 2022 ; model confidence set.", "Three conditions: beat every benchmark, corrected p below 5%, gain already positive before 2022; model confidence set."),
        ("0 sur 90 ; plusieurs modèles de volatilité font mieux depuis 2022 mais échouent à la correction ou avant 2022.", "0 of 90; several volatility models do better since 2022 but fail the correction or before 2022."),
        ("Un modèle utile pendant une crise peut être nuisible avant : choisir après coup serait tricher.", "A model useful during a crisis can be harmful before: choosing afterwards would be cheating."),
        ("La période finale avait déjà été vue ; seule une validation sur des données futures confirmerait un modèle.", "The final period had already been seen; only validation on future data would confirm a model.")],
    "regimes": [
        ("Le marché alterne-t-il entre des états calmes et agités, et peut-on le savoir sur le moment ?", "Does the market alternate between calm and turbulent states, and can this be known at the time?"),
        ("Le risque d’un négociant dépend de l’état du marché ; une crise mal détectée coûte cher.", "A trader's risk depends on the market state; a poorly detected crisis is costly."),
        ("Prix de New York ; volatilité sur 60 séances ; régime connu à la date de chaque prévision.", "New York prices; 60-session volatility; regime known at the date of each forecast."),
        ("Modèle de Markov à trois régimes, en temps réel et après coup ; règle simple au 80e centile ; 16 tests de modèles à régimes.", "Three-regime Markov model, in real time and with hindsight; simple 80th-percentile rule; 16 tests of regime models."),
        ("Une crise du 1er février 2024 au 3 septembre 2026, signalée après 5 séances ; mais 17 % de fausses alertes avant ; aucun modèle à régimes retenu.", "One crisis from 1 February 2024 to 3 September 2026, flagged after 5 sessions; but 17% false alarms before; no regime model retained."),
        ("Le régime se décrit bien après coup ; en temps réel, il aide peu à prévoir la volatilité.", "The regime is well described with hindsight; in real time it helps little to forecast volatility."),
        ("Une courbe tracée après coup donne une impression trompeuse de netteté.", "A curve drawn with hindsight gives a misleading impression of sharpness.")],
    "anticipations": [
        ("Le prix devance-t-il les statistiques officielles et l’autre grand marché, Londres ?", "Does the price lead official statistics and the other major market, London?"),
        ("Si le marché est efficient, l’information sur l’offre peut entrer dans le prix avant sa publication officielle : c’est ce que l’on teste.", "If the market is efficient, information on supply can enter the price before its official publication: this is what is tested."),
        ("47 révisions ICCO, broyages européens (ECA), prix de Londres et série négociable (Bloomberg, agrégats seulement).", "47 ICCO revisions, European grindings (ECA), London prices and tradable series (Bloomberg, aggregates only)."),
        ("Corrélations de rang, tests corrigés pour 14 tests, contrôles de réfutation fixés avant le calcul.", "Rank correlations, tests corrected for 14 tests, refutation controls set before computation."),
        ("Le prix bouge avant les révisions de l’offre (ρ = −0,39 pour le solde) mais p corrigée 0,055 ; broyages p = 0,07 ; écart Londres-New York non robuste.", "The price moves before supply revisions (ρ = −0.39 for the balance) but corrected p 0.055; grindings p = 0.07; London-New York spread not robust."),
        ("Compatible avec un marché qui apprend l’offre par d’autres canaux ; c’est le prix qui « prévoit » la statistique, pas l’inverse.", "Consistent with a market learning about supply through other channels; it is the price that “forecasts” the statistic, not the reverse."),
        ("Chiffres révisés, dates de publication estimées, effets des changements d’échéance.", "Revised figures, estimated publication dates, contract-roll effects.")],
    "laboratoire": [
        ("D’autres modèles, d’autres données ou des prévisions probabilistes changent-ils la conclusion ?", "Do other models, other data or probabilistic forecasts change the conclusion?"),
        ("Un échec peut venir du modèle, des données ou de la question posée : il faut savoir lequel.", "A failure can come from the model, the data or the question asked: one must know which."),
        ("Cinq programmes, 499 tests de décision, 2010-2026.", "Five programmes, 499 decision tests, 2010-2026."),
        ("Protocoles figés avant calcul, benchmarks les plus durs, correction de Holm, contrôles par sous-période.", "Protocols frozen before computation, hardest benchmarks, Holm correction, sub-period checks."),
        ("9 résultats retenus, tous sur la volatilité ou la dispersion ; aucun sur la direction.", "9 retained results, all on volatility or dispersion; none on direction."),
        ("La difficulté vient de la question (la direction), pas d’un manque de modèles.", "The difficulty comes from the question (direction), not from a lack of models."),
        ("Tests non indépendants, pas de période vierge, peu de fenêtres aux longs horizons.", "Non-independent tests, no untouched period, few windows at long horizons.")],
    "previsions": [
        ("De combien le prix risque-t-il de bouger, et avec quelle probabilité ?", "How much is the price likely to move, and with what probability?"),
        ("Pour un producteur, un négociant ou un chocolatier, l’ampleur probable des mouvements guide les marges, les couvertures et les achats.", "For a producer, trader or chocolate maker, the likely size of moves guides margins, hedges and purchases."),
        ("Cours publics CC=F mis à jour chaque soir ; validation sur la série négociable 2012-2026.", "Public CC=F prices updated every evening; validation on the tradable series 2012-2026."),
        ("Moteur HAR, distribution des résidus filtrés, sans dérive ; scores CRPS et Brier ; comparaison à GARCH et EWMA.", "HAR engine, filtered residual distribution, no drift; CRPS and Brier scores; comparison with GARCH and EWMA."),
        ("Intervalles bien calibrés à court terme mais pas meilleurs que GARCH ou EWMA ; probabilité de forte volatilité (P7) nettement meilleure que les benchmarks.", "Intervals well calibrated in the short term but no better than GARCH or EWMA; high-volatility probability (P7) clearly better than the benchmarks."),
        ("La volatilité persiste : c’est ce qui rend le risque partiellement prévisible.", "Volatility persists: this is what makes risk partly predictable."),
        ("Aucune direction ; intervalles trop étroits en crise ; pas un conseil d’investissement.", "No direction; intervals too narrow in a crisis; not investment advice.")],
    "suivi": [
        ("Les prévisions tiennent-elles sur des données que personne n’a encore vues ?", "Do the forecasts hold on data nobody has seen yet?"),
        ("C’est le seul test que la recherche ne peut pas influencer : il protège contre le surapprentissage.", "It is the only test the research cannot influence: it protects against overfitting."),
        ("Registre des prévisions émises chaque soir depuis le 20 décembre 2026, avec l’heure réelle d’émission.", "Register of forecasts issued every evening since 20 December 2026, with the actual issue time."),
        ("Ajout seul, jamais de réécriture ; statut fixé à l’émission ; évaluation à l’échéance.", "Append-only, never rewritten; status fixed at issue; evaluation at maturity."),
        ("Le suivi commence : les scores ne sont affichés qu’à partir d’un nombre minimal de prévisions évaluées par modèle et par horizon.", "Tracking is starting: scores are shown only from a minimum number of evaluated forecasts per model and horizon."),
        ("Les registres antérieurs des laboratoires sont classés rétrospectifs : ils ne comptent pas.", "The labs' earlier registers are classed as retrospective: they do not count."),
        ("Quelques semaines ne suffiront pas : il faudra des mois pour juger.", "A few weeks will not suffice: months will be needed to judge.")],
    "methode": [
        ("Comment les résultats sont-ils obtenus, et peut-on s’y fier ?", "How are the results obtained, and can they be trusted?"),
        ("Des règles fixées avant le calcul évitent de trouver ce que l’on cherche.", "Rules set before computation avoid finding what one is looking for."),
        ("Toutes les données du projet ; protocole daté (protocole.md) ; code et tests automatiques.", "All project data; dated protocol (protocole.md); code and automated tests."),
        ("Aucune information du futur, validation chronologique, variantes de robustesse, test de puissance.", "No information from the future, chronological validation, robustness variants, power test."),
        ("Aucune variante ne change la conclusion ; un effet net à court terme serait détecté, un effet faible à long terme peut échapper.", "No variant changes the conclusion; a clear short-term effect would be detected, a weak long-term one may escape."),
        ("Un résultat négatif robuste à la méthode est une information, pas un échec technique.", "A negative result robust to the method is information, not a technical failure."),
        ("Période finale réutilisée, modèles linéaires, facteurs absents.", "Final period reused, linear models, missing factors.")],
}


def _lien(cible):
    p, _, a = cible.partition("#")
    return f"{p}.qmd" + (f"#{a}" if a else "")


def fil(page):
    """Bandeau en tete de page : place dans la demarche et fiche de lecture depliable."""
    et = ETAPES_PAGE.get(page, [])
    points = "".join(f'<a class="{"on" if k + 1 in et else ""}" href="{_lien(c)}" title="{k + 1}. {T(*t)}">{k + 1}</a>' for k, (t, c) in enumerate(ETAPES))
    if et:
        noms = " · ".join(T(*ETAPES[k - 1][0]) for k in et)
        pl = len(et) > 1
        tete = T(f"Démarche, étape{'s' if pl else ''} {' et '.join(map(str, et))} sur 12 : {noms}", f"Approach, step{'s' if pl else ''} {' and '.join(map(str, et))} of 12: {noms}")
    else:
        tete = T("Page transversale : elle s’applique à toutes les étapes", "Cross-cutting page: it applies to every step")
    fiche = FICHES[page]
    corps = "".join(f"<dt>{T(*q)}</dt><dd>{T(*r)}</dd>" for q, r in zip(Q, fiche))
    corps += f"<dt>{T('Place dans le projet', 'Place in the project')}</dt><dd>{_place(page)}</dd>"
    return H(f'<div class="v3-fil"><p class="t">{tete}</p><nav class="pts" aria-label="{T("Étapes de la démarche", "Steps of the approach")}">{points}</nav>'
             f'<details class="v3-methode v3-fiche"><summary>{T("Fiche de lecture de cette page", "Reading sheet for this page")}</summary><dl>{corps}</dl></details></div>')


def _voisins(page):
    i = ORDRE.index(page)
    return (ORDRE[i - 1] if i > 0 else "index"), (ORDRE[i + 1] if i + 1 < len(ORDRE) else None)


def _place(page):
    av, ap = _voisins(page)
    s = T("Avant : ", "Before: ") + f'<a href="{av}.qmd">{T(*TITRES.get(av, ("Accueil", "Home")))}</a>'
    if ap:
        s += T(" · Ensuite : ", " · Next: ") + f'<a href="{ap}.qmd">{T(*TITRES[ap])}</a>'
    return s


SUITES = {
    "fondamentaux": ("Le prix réagit-il aux grands événements ?", "Does the price react to major events?"),
    "historique": ("Quelles hypothèses et quelles données ?", "Which hypotheses and which data?"),
    "donnees": ("Quelles variables survivent au tri ?", "Which variables survive the sorting?"),
    "selection": ("Quel effet ont-elles, et prévoient-elles ?", "What effect do they have, and do they forecast?"),
    "regression": ("Que disent ces résultats de l’économie du cacao ?", "What do these results say about the cocoa economy?"),
    "interpretation": ("Qu’auraient annoncé les modèles à l’époque ?", "What would the models have announced at the time?"),
    "prevision": ("Un modèle bat-il durablement ses benchmarks ?", "Does any model durably beat its benchmarks?"),
    "evaluation": ("Connaître l’état du marché aide-t-il ?", "Does knowing the market state help?"),
    "regimes": ("Le prix devance-t-il les statistiques ?", "Does the price lead the statistics?"),
    "anticipations": ("D’autres modèles et d’autres données changent-ils la conclusion ?", "Do other models and data change the conclusion?"),
    "laboratoire": ("Ce que l’on peut prévoir : le risque", "What can be forecast: risk"),
    "previsions": ("Les prévisions tiennent-elles en temps réel ?", "Do the forecasts hold in real time?"),
    "suivi": ("Comment les résultats sont obtenus", "How the results are obtained"),
}


def suite(page):
    """Carte « etape suivante » en fin de page."""
    _, ap = _voisins(page)
    if not ap:
        return H(f'<div class="v3-acces v3-suite"><a href="index.qmd"><b>{T("Retour à l’accueil", "Back to home")}</b><span>{T("Synthèse, parcours de lecture et plan du site", "Summary, reading path and site map")}</span></a></div>')
    return H(f'<div class="v3-acces v3-suite"><a href="{ap}.qmd"><b>{T("Étape suivante", "Next step")} : {T(*TITRES[ap])} →</b><span>{T(*SUITES[page])}</span></a></div>')


# --------------------------------------------------------------------------- hypotheses economiques des huit familles
FAMILLES = [
    (("Climat", "Climate"),
     ("Pluie, température et humidité du sol en Afrique de l’Ouest et en Amérique latine agissent sur les rendements des cacaoyers, donc sur l’offre de la campagne suivante. Une sécheresse ou un excès de pluie (qui favorise la pourriture brune) réduirait la récolte et ferait monter le prix.",
      "Rainfall, temperature and soil moisture in West Africa and Latin America act on cocoa tree yields, hence on the next season's supply. A drought or excess rain (which favours black pod) would reduce the harvest and raise the price."),
     ("offre agricole, chocs d’offre, délais de transmission", "agricultural supply, supply shocks, transmission lags"),
     ("Aucune variable climatique n’est retenue de façon stable par le LASSO ; les prévisions de récolte par le climat et les satellites ne battent pas « production inchangée », et la « surprise » de récolte ne prévoit pas le prix.",
      "No climate variable is stably retained by the LASSO; climate- and satellite-based harvest forecasts do not beat “unchanged production”, and the harvest “surprise” does not forecast the price."),
     "fondamentaux.qmd#climat-et-satellites"),
    (("Géopolitique", "Geopolitics"),
     ("La production est concentrée dans quelques pays. Instabilité politique, suspension des ventes à terme, prix garantis aux planteurs ou taxes à l’export peuvent perturber l’offre et ajouter une prime de risque au prix.",
      "Production is concentrated in a few countries. Political instability, suspension of forward sales, guaranteed farmgate prices or export taxes can disrupt supply and add a risk premium to the price."),
     ("prime de risque, concentration de l’offre, politiques de commercialisation", "risk premium, supply concentration, marketing policies"),
     ("Les indices géopolitiques ne dépassent pas le seuil de bruit ; aucune des 13 annonces étudiées ne provoque de réaction significative après correction.",
      "Geopolitical indices do not exceed the noise threshold; none of the 13 announcements studied causes a significant reaction after correction."),
     "historique.qmd"),
    (("Biodiversité", "Biodiversity"),
     ("Déforestation, vieillissement des vergers, usage d’engrais et de pesticides, incendies et maladies agiraient lentement sur les rendements agricoles et la capacité de production à long terme.",
      "Deforestation, ageing orchards, fertiliser and pesticide use, fires and diseases would act slowly on yields and long-term production capacity."),
     ("capacité de production, effets de long terme", "production capacity, long-run effects"),
     ("Une seule variable (rendement agricole en République dominicaine) est significative, mais retenue 3 années sur 17 : la famille ne dépasse pas le bruit. Les données agricoles sont annuelles et publiées tard (FAOSTAT : début de l’année N+2).",
      "A single variable (agricultural yield in the Dominican Republic) is significant, but retained 3 years out of 17: the family does not exceed noise. Agricultural data are annual and published late (FAOSTAT: start of year N+2)."),
     "regression.qmd"),
    (("Coûts de production", "Production costs"),
     ("Engrais, énergie, transport et taux de change (cedi ghanéen, franc CFA) modifient la marge des producteurs et, à terme, l’offre. Un dollar fort renchérit le cacao pour les acheteurs hors zone dollar.",
      "Fertiliser, energy, transport and exchange rates (Ghanaian cedi, CFA franc) change producers' margins and, eventually, supply. A strong dollar makes cocoa dearer for buyers outside the dollar area."),
     ("coûts marginaux, change, transmission des prix", "marginal costs, exchange rates, price pass-through"),
     ("Rien de stable : la meilleure variable de la famille (dollar / cedi) n’est retenue que 8 % du temps.",
      "Nothing stable: the family's best variable (dollar / cedi) is retained only 8% of the time."),
     "interpretation.qmd"),
    (("Production et offre", "Production and supply"),
     ("À court terme, l’offre de cacao est peu élastique : un cacaoyer met plusieurs années à produire. Un déficit fait baisser les stocks ; quand le ratio stocks/broyages est bas, le prix doit monter pour rationner la demande (théorie du stockage).",
      "In the short run cocoa supply is inelastic: a cocoa tree takes several years to bear fruit. A deficit draws stocks down; when the stocks-to-grindings ratio is low, the price must rise to ration demand (theory of storage)."),
     ("élasticité de l’offre, stocks, théorie du stockage, solde offre-demande", "supply elasticity, stocks, theory of storage, supply-demand balance"),
     ("Les grands épisodes concordent avec le solde mondial, mais les fondamentaux publiés ne prévoient pas le prix (0 test retenu sur 30 dans Cacao Fundamentals, aucun modèle à 3-12 mois) ; le prix bouge avant les révisions de l’ICCO.",
      "Major episodes match the world balance, but published fundamentals do not forecast the price (0 of 30 tests retained in Cacao Fundamentals, no 3-12-month model); the price moves before ICCO revisions."),
     "fondamentaux.qmd"),
    (("Marchés financiers", "Financial markets"),
     ("Le cacao est coté en dollars sur des marchés à terme : le dollar, les taux d’intérêt (coût de financement des stocks), l’appétit pour le risque et les autres matières premières pourraient le faire bouger. Le passé du prix lui-même résume l’information déjà intégrée.",
      "Cocoa is quoted in dollars on futures markets: the dollar, interest rates (cost of financing stocks), risk appetite and other commodities could move it. The price's own past summarises the information already absorbed."),
     ("marchés à terme, coût de portage, efficience informationnelle", "futures markets, cost of carry, informational efficiency"),
     ("Seule famille au-dessus du bruit, de peu, surtout grâce au passé du cacao ; la volatilité passée est le seul effet robuste. New York et Londres bougent ensemble le même jour, sans que l’un précède l’autre.",
      "The only family above noise, barely, mainly thanks to cocoa's own past; past volatility is the only robust effect. New York and London move together on the same day, with neither leading."),
     "interpretation.qmd"),
    (("Investisseurs et biais comportementaux", "Investors and behavioural biases"),
     ("Les fonds spéculatifs suivent souvent les tendances ; l’attention médiatique et les comportements moutonniers pourraient amplifier les mouvements au-delà des fondamentaux.",
      "Speculative funds often follow trends; media attention and herd behaviour could amplify moves beyond fundamentals."),
     ("finance comportementale, suivi de tendance, asymétrie d’information", "behavioural finance, trend following, information asymmetry"),
     ("Les positions des fonds accompagnent le prix sur la même période (environ +2,7 % par écart-type), mais sans sens de causalité et sans pouvoir de prévision ; les 116 stratégies de tendance ne sont pas retenues.",
      "Fund positions go along with the price over the same period (about +2.7% per standard deviation), but with no causal direction and no forecasting power; the 116 trend strategies are not retained."),
     "interpretation.qmd"),
    (("Demande et substituts", "Demand and substitutes"),
     ("La demande de chocolat réagit peu au prix à court terme (demande peu élastique) ; les broyages mesurent la demande industrielle ; les cours des chocolatiers et du sucre reflètent les anticipations de la filière.",
      "Chocolate demand reacts little to the price in the short run (inelastic demand); grindings measure industrial demand; chocolate makers' shares and sugar prices reflect industry expectations."),
     ("élasticité-prix de la demande, biens complémentaires et substituts", "price elasticity of demand, complements and substitutes"),
     ("L’action Lindt revient pour les rendements à 60 séances sans gain de prévision ; la surprise de broyages européens n’est pas retenue (p = 0,07).",
      "Lindt shares recur for 60-session returns with no forecasting gain; the European grindings surprise is not retained (p = 0.07)."),
     "anticipations.qmd#broyages"),
]


def familles_hypotheses():
    tete = "<p>" + T("Chaque famille de données correspond à une hypothèse économique, formulée avant les calculs. Les mécanismes ci-dessous sont des <b>hypothèses théoriques</b> ; la dernière ligne de chaque bloc dit ce que les données ont effectivement montré.",
                     "Each data family corresponds to an economic hypothesis, stated before the computations. The mechanisms below are <b>theoretical hypotheses</b>; the last line of each block says what the data actually showed.") + "</p>"
    blocs = "".join(
        f'<details class="v3-methode v3-prog"><summary>{T(*n)}</summary><dl>'
        f'<dt>{T("Hypothèse et mécanisme de transmission", "Hypothesis and transmission mechanism")}</dt><dd>{T(*m)}</dd>'
        f'<dt>{T("Notions économiques", "Economic concepts")}</dt><dd>{T(*c)}</dd>'
        f'<dt>{T("Ce que montrent les données", "What the data show")}</dt><dd>{T(*r)} <a href="{lien}">{T("Détail", "Details")} →</a></dd></dl></details>'
        for n, m, c, r, lien in FAMILLES)
    fin = "<p>" + T("<b>Lecture d’ensemble.</b> Les canaux économiques existent, mais leur information est publique et souvent tardive : un marché à terme liquide l’intègre avant qu’elle serve à prévoir. C’est l’hypothèse d’efficience informationnelle, compatible avec les résultats sans être démontrée par eux.",
                    "<b>Overall reading.</b> The economic channels exist, but their information is public and often late: a liquid futures market absorbs it before it can be used to forecast. This is the informational efficiency hypothesis, consistent with the results without being demonstrated by them.") + "</p>"
    return H(tete + blocs + fin)


def formation_prix():
    """Encadre pedagogique sur la formation du prix d'un contrat a terme (cadre theorique, pas un resultat du projet)."""
    return H('<details class="v3-methode" open><summary>' + T("Comment se forme le prix d’un contrat à terme de cacao (cadre théorique)", "How a cocoa futures price is formed (theoretical framework)") + "</summary><ul>"
             + "<li>" + T("<b>Contrat à terme.</b> Un engagement à livrer ou recevoir du cacao à une date future, à un prix fixé aujourd’hui. À l’échéance, le prix à terme converge vers le prix physique.", "<b>Futures contract.</b> A commitment to deliver or receive cocoa at a future date, at a price set today. At expiry, the futures price converges to the physical price.") + "</li>"
             + "<li>" + T("<b>Coût de portage.</b> Garder du cacao coûte (stockage, financement) mais rapporte un « rendement d’opportunité » quand le cacao est rare. Quand les stocks sont bas, l’échéance proche cote au-dessus de l’éloignée : la courbe est inversée. Le projet utilise cette pente de la courbe comme variable.", "<b>Cost of carry.</b> Holding cocoa costs money (storage, financing) but yields a “convenience yield” when cocoa is scarce. When stocks are low, the near contract trades above the distant one: the curve is inverted. The project uses this curve slope as a variable.") + "</li>"
             + "<li>" + T("<b>Offre et demande.</b> L’offre réagit lentement (plusieurs années pour un nouveau verger) et la demande peu au prix : un petit déficit peut donc provoquer une forte hausse.", "<b>Supply and demand.</b> Supply reacts slowly (several years for a new orchard) and demand little to price: a small deficit can therefore cause a large rise.") + "</li>"
             + "<li>" + T("<b>Anticipations et efficience.</b> Le prix reflète ce que les acteurs savent et anticipent. Si l’information publique y est déjà intégrée, elle ne permet pas de prévoir les variations suivantes : c’est ce que testent les pages suivantes.", "<b>Expectations and efficiency.</b> The price reflects what market participants know and expect. If public information is already absorbed, it cannot forecast subsequent changes: this is what the following pages test.") + "</li>"
             + "<li>" + T("<b>Prime de risque.</b> Producteurs et chocolatiers se couvrent ; les investisseurs qui prennent l’autre côté peuvent exiger une rémunération, qui s’ajoute au prix attendu.", "<b>Risk premium.</b> Producers and chocolate makers hedge; investors taking the other side may require compensation, added to the expected price.") + "</li></ul>"
             + "<p class=\"v3-notes\">" + T("Cadre général d’économie des matières premières, rappelé pour lire les résultats ; ce ne sont pas des résultats du projet.", "General commodity-economics framework, recalled to read the results; these are not project results.") + "</p></details>")


# --------------------------------------------------------------------------- accueil : parcours de lecture et schema
def parcours_lecture():
    """Quatre parcours de lecture du site (1, 5 et 15 minutes, approfondi) ; remplace l'ancien parcours en six liens."""
    def l(h, t):
        return f'<a href="{h}">{t}</a>'
    niv = [
        (T("1 minute", "1 minute"), T("La réponse et ce qu’on retient", "The answer and the takeaways"),
         [l("#essentiel", T("Accueil, « En 30 secondes »", "Home, “In 30 seconds”")), l("laboratoire.qmd#essentiel", T("Laboratoire, l’essentiel", "Lab, the essentials"))]),
        (T("5 minutes", "5 minutes"), T("Contexte, démarche, résultats", "Context, approach, results"),
         [l("#trois-minutes", T("Accueil, « En 3 minutes »", "Home, “In 3 minutes”")), l("laboratoire.qmd#retenus", T("Les 9 résultats retenus", "The 9 retained results")),
          l("previsions.qmd", T("Prévisions & Risques, synthèse", "Forecasts & Risk, summary"))]),
        (T("15 minutes", "15 minutes"), T("La démarche, une page par étape clé (lire la fiche en tête de chaque page)", "The approach, one page per key step (read the sheet at the top of each page)"),
         [l("fondamentaux.qmd", T("Fondamentaux", "Fundamentals")), l("donnees.qmd#hypotheses", T("Hypothèses", "Hypotheses")), l("selection.qmd", T("Sélection", "Selection")),
          l("regression.qmd", T("Régression", "Regression")), l("evaluation.qmd", T("Évaluation", "Evaluation")), l("laboratoire.qmd#chronologie", T("Laboratoire", "Lab")),
          l("previsions.qmd", T("Prévisions", "Forecasts")), l("suivi.qmd", T("Suivi", "Tracking"))]),
        (T("En profondeur", "In depth"), T("Toutes les pages dans l’ordre de la démarche, puis la méthode", "All pages in the order of the approach, then the method"),
         [l("#demarche", T("La démarche en 12 étapes", "The 12-step approach")), l("methode.qmd", T("Méthode et reproduction", "Method and reproduction")),
          l("laboratoire.qmd#amendements", T("Amendements", "Amendments")), l("laboratoire.qmd#references", T("Références", "References"))]),
    ]
    cartes = "".join(f'<div class="carte"><p class="d">{d}</p><p class="q">{q}</p><p class="l">{" · ".join(x)}</p></div>' for d, q, x in niv)
    return H(f'<p class="titre-fig">{T("Parcours de lecture du site", "Reading paths through the site")}</p><div class="v3-lecture">{cartes}</div>')


PHASES = [(("Comprendre", "Understand"), (1, 3)), (("Mesurer", "Measure"), (4, 7)), (("Prévoir", "Forecast"), (8, 10)), (("Appliquer", "Apply"), (11, 12))]


def demarche_schema():
    """Schema de la demarche : douze etapes en quatre phases, chacune reliee a sa page."""
    cols = ""
    for nom, (a, b) in PHASES:
        items = "".join(f'<li><a href="{_lien(ETAPES[k - 1][1])}"><span class="n">{k}</span>{T(*ETAPES[k - 1][0])}</a></li>' for k in range(a, b + 1))
        cols += f'<div class="phase"><p class="p">{T(*nom)}</p><ol>{items}</ol></div>'
    note = T("Chaque étape mène à la suivante : le marché suggère des hypothèses, les données les rendent testables, les tests de prévision les jugent ; l’échec sur la direction a conduit à explorer d’autres méthodes, puis à prévoir ce qui est prévisible (le risque) et à le vérifier en temps réel. Chaque page rappelle en tête son étape.",
             "Each step leads to the next: the market suggests hypotheses, the data make them testable, forecasting tests judge them; the failure on direction led to exploring other methods, then to forecasting what is predictable (risk) and checking it in real time. Each page recalls its step at the top.")
    return H(f'<div class="v3-demarche" role="list">{cols}</div><p class="v3-notes">{note}</p>')


def methode_documents():
    """Methode : ou trouver protocoles, decisions, amendements, references (centralises sans dupliquer)."""
    e = [("laboratoire.qmd#amendements", T("Amendements aux protocoles", "Protocol amendments"), T("date, moment (avant ou après un résultat) et contenu de chaque écart au plan", "date, timing (before or after a result) and content of each deviation from plan")),
         ("laboratoire.qmd#limites", T("Limites statistiques", "Statistical limits"), T("tests non indépendants, réutilisation de 2022-2026, puissance", "non-independent tests, reuse of 2022-2026, power")),
         ("laboratoire.qmd#references", T("Références", "References"), T("ouvrages de méthode et sources de données citées", "method works and data sources cited")),
         ("laboratoire.qmd#glossaire", T("Glossaire", "Glossary"), T("LASSO, HAR, Holm, Brier, CRPS, walk-forward…", "LASSO, HAR, Holm, Brier, CRPS, walk-forward…")),
         ("suivi.qmd#audit", T("Registres et dates d’émission", "Registers and issue dates"), T("statut prospectif ou rétrospectif de chaque registre", "prospective or retrospective status of each register"))]
    return H('<nav class="v3-acces">' + "".join(f'<a href="{h}"><b>{t}</b><span>{s}</span></a>' for h, t, s in e) + "</nav>"
             + "<p>" + T("<b>Horizons.</b> Les horizons sont comptés en séances de cotation : 20 séances font environ un mois, 60 environ trois mois, 120 environ six mois. L’étude des fondamentaux (V2) parle en mois parce que ses données (bulletins trimestriels de l’ICCO, FAOSTAT annuel) changent lentement ; les autres études parlent en séances.",
                         "<b>Horizons.</b> Horizons are counted in trading sessions: 20 sessions are about one month, 60 about three months, 120 about six months. The fundamentals study (V2) speaks in months because its data (quarterly ICCO bulletins, annual FAOSTAT) change slowly; the other studies speak in sessions.") + "</p>"
             + '<p class="v3-notes">' + T("Les règles de chaque étude sont datées dans protocole.md (projet principal, points 1 à 27) et dans le protocole de chaque laboratoire ; les résultats bruts sont dans outputs/metriques/ et dans les dossiers des laboratoires.",
                                          "The rules of each study are dated in protocole.md (main project, points 1 to 27) and in each lab's protocol; raw results are in outputs/metriques/ and in the lab folders.") + "</p>")
