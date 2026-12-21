"""Pages V2 du site (phases 2 a 7). Complete et remplace une partie de _textes.P ; les pages LASSO + OLS sont conservees."""
from _textes import P as LASSO
from _textes import C, code, note

BASE = dict(LASSO)
P = {}


def pcg(k: str, d: int = 0) -> str:
    return f"`{{python}} L.txt(L.pc(G['{k}'], {d}))`"


# ---------------------------------------------------------------------------------------------- Synthese
P["index"] = (("Le prix du cacao : l’expliquer, le prévoir ?", "The price of cocoa: can it be explained, or forecast?"),
              ("Étude des contrats à terme de New York, 2005-2026", "A study of New York cocoa futures, 2005–2026"), [
    ("""::: {.reponse}
Aucun des modèles testés ne prévoit, de façon démontrée, le prix du cacao mieux que l’hypothèse « le prix ne bouge pas ». Sa volatilité, elle, est en partie prévisible, surtout à partir de son propre passé.
:::
""", """::: {.reponse}
None of the models tested is proven to forecast the price of cocoa better than assuming “the price does not move”. Its volatility, however, is partly predictable, mostly from its own past.
:::
"""),
    (code("""L.chiffres([
  (L.nb(G['dernier'], 0) + " $/t", "dernier prix de l’étude, le " + G['date']),
  (f"0 / {G['n_modeles']}", "combinaison de modèle, de cible et d’horizon remplit toutes les conditions de réussite"),
  (L.pc(G['har20']), "de la volatilité à 20 séances expliquée hors échantillon par un modèle simple, le HAR"),
])"""), code("""L.chiffres([
  ("$" + L.nb(G['dernier'], 0), "per tonne, last price in the study, on " + G['date']),
  (f"0 / {G['n_modeles']}", "combinations of model, target and horizon meet every success condition"),
  (L.pc(G['har20']), "of 20-session volatility explained out of sample by a simple model, the HAR"),
])""")),
    C("L.montrer(V.fig_prix_regime())"),
    note("Prix de clôture de CC=F (Yahoo Finance). En beige : probabilité du régime agité supérieure à 50 %, calculée avec les seules données connues à la date.",
         "CC=F closing price (Yahoo Finance). Beige: probability of the turbulent regime above 50%, computed only with data known at the time."),
    ("## Les réponses en bref\n", "## The answers in brief\n"), C("V.tab_constats()"),
    ("""## Deux questions à ne pas confondre

**Expliquer** : qu’est-ce qui a accompagné les mouvements passés ? Un modèle peut s’ajuster au passé parce qu’il l’a déjà vu. **Prévoir** : qu’aurait-on pu annoncer avec les seules informations publiées à l’époque ? Sur ce site, seul le second cas est appelé une prévision.

Le rendement (de combien le prix bouge), le sens (hausse ou baisse) et la volatilité (avec quelle agitation) sont aussi trois problèmes différents, avec des modèles séparés.

## La méthode de base

1. Le **LASSO** trie 287 variables économiques, financières, climatiques, géopolitiques et agricoles.
2. Une **régression linéaire** mesure l’effet de celles qui restent.
3. Chaque prévision porte sur une année que le modèle n’a pas vue. La période 2022-2026, avec la crise de 2024, sert d’examen final.

D’autres modèles ont ensuite été comparés à cette base : séries temporelles, régimes, fondamentaux et combinaisons.

## Ce que l’étude ne dit pas

Elle ne prouve pas que le climat ou l’offre sont sans effet sur le cacao. Elle montre que ces données publiques, une fois publiées, n’ont pas aidé à prévoir le prix. Un signal faible à long horizon a pu passer inaperçu : le [test de puissance](methode.qmd#quelle-taille-de-signal-peut-on-détecter) en donne la mesure.
""", """## Two questions that should not be confused

**Explaining**: what went along with past movements? A model can fit the past because it has already seen it. **Forecasting**: what could have been announced with only the information published at the time? On this site, only the second case is called a forecast.

Return (how far the price moves), direction (up or down) and volatility (how turbulent) are also three different problems, with separate models.

## The baseline method

1. The **LASSO** sorts 287 economic, financial, climatic, geopolitical and agricultural variables.
2. A **linear regression** measures the effect of those that remain.
3. Every forecast is for a year the model has not seen. The 2022–2026 period, with the 2024 crisis, is the final exam.

Other models were then compared with this baseline: time series, regimes, fundamentals and combinations.

## What the study does not say

It does not prove that climate or supply have no effect on cocoa. It shows that these public data, once published, did not help forecast the price. A weak signal at long horizons may have gone unnoticed: the [power test](methode.qmd#how-large-must-a-signal-be-to-be-detected) measures this.
""")])

# ---------------------------------------------------------------------------------------------- Donnees
_b = BASE["donnees"][2]
P["donnees"] = (("Données de marché et variables", "Market data and variables"), ("Le contrat de New York et 251 séries publiques", "The New York contract and 251 public series"), _b[:6] + [
    ("""Les analyses ajoutées au LASSO utilisent deux sources de plus : les bulletins de l’Organisation internationale du cacao (ICCO), relevés édition par édition pour connaître les chiffres publiés à chaque date, et des cours Bloomberg sous licence. Ces derniers ne sont pas publiés ici : seuls des résultats agrégés apparaissent.
""", """The analyses added to the LASSO use two more sources: the bulletins of the International Cocoa Organization (ICCO), recorded edition by edition to know which figures were published at each date, and licensed Bloomberg prices. The latter are not published here: only aggregate results appear.
""")] + _b[6:])

# ---------------------------------------------------------------------------------------------- Analyse historique
P["historique"] = (("Vingt ans d’histoire du cacao", "Twenty years of cocoa history"), ("Ruptures, crises et événements, analysés après coup", "Breaks, crises and events, analysed with hindsight"), [
    ("""Cette page décrit le passé. Elle ne contient aucune prévision.

## Quand la volatilité a-t-elle changé de niveau ?
""", """This page describes the past. It contains no forecast.

## When did volatility change level?
"""),
    C("L.montrer(V.fig_ruptures())"),
    note("Gris : volatilité de chaque mois. Brun : niveau moyen entre deux ruptures, repérées par un test statistique (Bai-Perron).", "Grey: volatility of each month. Brown: average level between two breaks, located by a statistical test (Bai-Perron)."),
    ("""Le même test ne trouve **aucune rupture du rendement moyen**. C’est l’agitation du marché qui change durablement, pas sa tendance.

Ces dates sont connues après coup : le test a besoin d’au moins 20 mois de recul pour les repérer.

## Quatre épisodes, quatre histoires
""", """The same test finds **no break in the average return**. It is the market’s turbulence that changes durably, not its trend.

These dates are known with hindsight: the test needs at least 20 months of later data to find them.

## Four episodes, four stories
"""),
    C("V.tab_episodes()"),
    note("Contrat réellement détenu à New York, sans les sauts dus aux changements d’échéance. Solde : production moins consommation pour la campagne indiquée, estimation ICCO.", "Contract actually held in New York, without jumps caused by contract changes. Balance: production minus consumption for the season shown, ICCO estimate."),
    ("""La chute de 2016-2017 va avec un excédent mondial et la hausse de 2023-2025 avec un fort déficit. La concordance est claire, mais quatre épisodes ne suffisent pas à établir une règle.

## Les événements marquants ont-ils fait bouger le prix ?

On compare le mouvement du prix sur deux séances, à partir de l’annonce, à celui des périodes ordinaires. La liste des 13 événements a été fixée avant le calcul, et chaque date renvoie à sa source.
""", """The 2016–2017 fall goes with a world surplus and the 2023–2025 rise with a large deficit. The match is clear, but four episodes are not enough to establish a rule.

## Did major events move the price?

The price move over two sessions, starting with the announcement, is compared with ordinary periods. The list of 13 events was fixed before the computation, and each date links to its source.
"""),
    C("V.tab_evenements()"),
    note("p corrigée : méthode de Holm, car 13 tests faits ensemble produisent facilement un faux positif. Ces 13 tests de réaction, comme le test de ruptures, sont descriptifs : ils ne figurent pas parmi les 499 tests de décision du projet (décompte détaillé dans le laboratoire de recherche).", "Adjusted p: Holm’s method, because 13 tests run together easily produce a false positive. These 13 reaction tests, like the break test, are descriptive: they are not among the project’s 499 decision tests (detailed count in the research lab)."),
    ("""**Aucune réaction n’est significative après correction.** La plus forte suit le 30 septembre 2024, avec une baisse. Cela ne veut pas dire que ces décisions n’ont rien changé : elles ont pu être anticipées, ou agir lentement.

## Quels facteurs accompagnent le prix ?

Trois pages détaillent la méthode de base : la [sélection des variables par LASSO](selection.qmd), la [régression linéaire](regression.qmd) et l’[interprétation économique](interpretation.qmd).
""", """**No reaction is significant after correction.** The strongest follows 30 September 2024, with a fall. This does not mean these decisions changed nothing: they may have been anticipated, or have acted slowly.

## Which factors go along with the price?

Three pages cover the baseline method: [LASSO variable selection](selection.qmd), [linear regression](regression.qmd) and [economic interpretation](interpretation.qmd).
""")])
for _k in ("selection", "regression", "interpretation"):
    P[_k] = BASE[_k]

# ---------------------------------------------------------------------------------------------- Regimes
P["regimes"] = (("Les régimes du marché", "Market regimes"), ("Marché calme ou agité : peut-on le savoir sur le moment ?", "Calm or turbulent market: can it be known at the time?"), [
    ("""Un modèle de Markov suppose que le marché passe d’un état à un autre, chacun avec sa volatilité. Estimé sur toute la période, il en distingue trois : environ `{python} L.nb(G['vols'][0], 0)`, `{python} L.nb(G['vols'][1], 0)` et `{python} L.nb(G['vols'][2], 0)` % de volatilité annuelle.

## Ce qu’on voit sur le moment, et ce qu’on voit après
""", """A Markov model assumes that the market moves from one state to another, each with its own volatility. Estimated over the whole period, it finds three: about `{python} L.nb(G['vols'][0], 0)`, `{python} L.nb(G['vols'][1], 0)` and `{python} L.nb(G['vols'][2], 0)`% annual volatility.

## What is seen at the time, and what is seen afterwards
"""),
    C("L.montrer(V.fig_regimes())"),
    note("En temps réel : modèle estimé sur les années précédentes et prix connus à la date. Après coup : modèle estimé sur toute la période, qui connaît donc la suite. Une séance sur cinq est tracée.",
         "In real time: model estimated on previous years and prices known at the date. With hindsight: model estimated over the whole period, so it knows what comes next. One session in five is plotted."),
    ("""Après coup, l’histoire est simple : une seule crise, du `{python} G['debut']` au `{python} G['fin']`. Sur le moment, le modèle l’a signalée au bout de `{python} G['retard']` séances. Mais il avait aussi classé comme agitées """ + pcg("fausses") + """ des séances entre 2010 et 2023, qui paraissent calmes avec le recul.

Une courbe tracée après coup donne donc une impression trompeuse de netteté.
""", """With hindsight, the story is simple: a single crisis, from `{python} G['debut']` to `{python} G['fin']`. At the time, the model flagged it after `{python} G['retard']` sessions. But it had also classed as turbulent """ + pcg("fausses") + """ of sessions between 2010 and 2023, which look calm in retrospect.

A curve drawn with hindsight therefore gives a misleading impression of clarity.
"""),
    C("V.tab_identification()"),
    ("""Une règle simple, fondée sur la volatilité des 60 dernières séances, donne un classement proche. Elle a réagi un peu plus tard à la crise de 2024, au bout de 15 séances.

## Connaître le régime aide-t-il à prévoir la volatilité ?
""", """A simple rule, based on volatility over the last 60 sessions, gives a similar classification. It reacted slightly later to the 2024 crisis, after 15 sessions.

## Does knowing the regime help forecast volatility?
"""),
    C("V.tab_par_regime()"),
    note("Erreur moyenne (RMSE) sur le logarithme de la volatilité à 20 séances ; la plus faible de chaque colonne est en gras. Le régime est celui connu au moment de la prévision.",
         "Average error (RMSE) on log volatility over 20 sessions; the lowest in each column is in bold. The regime is the one known when the forecast is made."),
    ("""Depuis 2022, le HAR-RV-X, qui ajoute des données intrajournalières et de marché, fait mieux que le HAR. Avant 2022, c’était l’inverse, dans les deux régimes. Aucun des 16 tests de modèles à régimes ne remplit les conditions de réussite.
""", """Since 2022, the HAR-RV-X, which adds intraday and market data, does better than the HAR. Before 2022 it was the opposite, in both regimes. None of the 16 tests of regime models meets the success conditions.
""")])


# ---------------------------------------------------------------------------------------------- Prevision
def horizons(l: int) -> str:
    return "::: {.panel-tabset}\n" + "".join(f"\n### {h} {('séances', 'sessions')[l]}\n\n" + code(f"L.montrer(V.fig_trajectoire({h}))") for h in (120, 60, 20, 5)) + "\n:::\n"


P["prevision"] = (("Prévisions historiques (étude V2)", "Historical forecasts (V2 study)"), ("Ce que les modèles annonçaient avant, et ce qui s’est passé, jusqu’au 3 novembre 2026", "What the models announced beforehand, and what happened, up to 3 November 2026"), [
    ("""## Prix prévu et prix observé

Chaque point de la courbe brune a été calculé avec les seules données disponibles à sa date, puis placé au jour qu’il cherchait à prévoir.
""", """## Forecast price and observed price

Each point on the brown curve was computed only with data available at its date, then placed on the day it was trying to forecast.
"""),
    (horizons(0), horizons(1)),
    note("Échelle logarithmique. Cliquer sur « Ajusté après coup » dans la légende pour afficher le modèle estimé sur toute la période : il a déjà vu les prix qu’il reproduit, ce n’est pas une prévision. Le trait isolé à droite est la dernière fourchette, encore ouverte à la fin de l’étude.",
         "Logarithmic scale. Click “Fitted with hindsight” in the legend to show the model estimated over the whole period: it has already seen the prices it reproduces, so it is not a forecast. The isolated bar on the right is the last range, still open at the end of the study."),
    ("""**Pourquoi la prévision semble-t-elle suivre le prix ?** Elle part du prix du jour, puis ajoute une variation souvent proche de zéro. La courbe ressemble donc au prix avec du retard. Cette ressemblance n’est pas un succès : à tous les horizons, l’hypothèse « le prix ne bouge pas » fait au moins aussi bien.

## Et ensuite ? Des fourchettes plutôt qu’un chiffre
""", """**Why does the forecast seem to follow the price?** It starts from the price of the day, then adds a change that is often close to zero. The curve therefore looks like the price with a delay. That resemblance is not a success: at every horizon, assuming “the price does not move” does at least as well.

## What next? Ranges rather than a single figure
"""),
    C("L.montrer(V.fig_futur())"), C("V.tab_futur()"),
    note("Calcul figé à la dernière date de l’étude ; il n’est pas mis à jour chaque jour. Dates approximatives, sans les jours fériés. Les fourchettes sont centrées sur le prix du jour et leur largeur suit la volatilité prévue par le HAR. Le prix récent est sur la page [Marché](marche.qmd).",
         "Computation fixed at the last date of the study; it is not updated daily. Approximate dates, ignoring public holidays. Ranges are centred on the price of the day and their width follows the volatility forecast by the HAR. The recent price is on the [Market](marche.qmd) page."),
    ("""Les points LASSO + OLS sont donnés pour mémoire : ce modèle n’a pas battu l’hypothèse d’un prix inchangé.

## Ces fourchettes sont-elles fiables ?

Une fourchette à 80 % devrait contenir le prix 8 fois sur 10. Voici ce qui s’est réellement passé.
""", """The LASSO + OLS points are shown for reference: this model did not beat the assumption of an unchanged price.

## Are these ranges reliable?

An 80% range should contain the price 8 times out of 10. Here is what actually happened.
"""),
    C("V.tab_couverture()"),
    ("""Adapter la largeur à la volatilité améliore nettement le résultat depuis 2022, mais les fourchettes restent **trop étroites**, surtout à long horizon : à 120 séances, celle à 80 % n’a contenu le prix que dans """ + pcg("c80_120") + """ des cas. Ces cas se chevauchent beaucoup : à cet horizon, la période ne contient que 9 fenêtres indépendantes.

## La volatilité, plus prévisible que le prix
""", """Adapting the width to volatility clearly improves the result since 2022, but the ranges remain **too narrow**, especially at long horizons: at 120 sessions, the 80% range contained the price in only """ + pcg("c80_120") + """ of cases. These cases overlap heavily: at this horizon, the period contains only 9 independent windows.

## Volatility, more predictable than the price
"""),
    C("L.montrer(V.fig_volatilite())"),
    note("Volatilité annualisée, à la date de la prévision. Le HAR est une régression sur trois volatilités passées (5, 20 et 60 séances).", "Annualised volatility, at the forecast date. The HAR is a regression on three past volatilities (5, 20 and 60 sessions)."),
    ("""Le HAR suit les grands changements de niveau, mais réagit avec retard aux pics soudains. La page [Évaluation](evaluation.qmd) le compare à des modèles plus complexes.
""", """The HAR follows large changes in level, but reacts late to sudden spikes. The [Evaluation](evaluation.qmd) page compares it with more complex models.
""")])

# ---------------------------------------------------------------------------------------------- Fondamentaux
P["fondamentaux"] = (("Analyse fondamentale", "Fundamental analysis"), ("Production, consommation et stocks : que disent-ils du prix ?", "Production, consumption and stocks: what do they say about the price?"), [
    ("""Quand le monde consomme plus de cacao qu’il n’en produit, les stocks baissent et le prix devrait monter. Cette logique se voit dans les grands épisodes récents, mais elle n’a pas aidé à prévoir.

## Le solde mondial
""", """When the world consumes more cocoa than it produces, stocks fall and the price should rise. This logic shows in the major recent episodes, but it did not help with forecasting.

## The world balance
"""),
    C("L.montrer(V.fig_soldes())"),
    note("Source : bulletins de l’ICCO, dernière estimation relevée pour chaque campagne. Bleu : excédent. Brun : déficit. La campagne 2008/09 manque : aucun bulletin relevé ne la donne.", "Source: ICCO bulletins, latest recorded estimate for each season. Blue: surplus. Brown: deficit. The 2008/09 season is missing: no recorded bulletin gives it."),
    ("""## Le prix devance-t-il les statistiques ?

L’ICCO révise ses estimations d’une édition à l’autre. Sur `{python} G['n_rev']` révisions, le prix a plutôt **monté avant** celles qui allaient vers le déficit, et baissé avant les autres (corrélation de rang de `{python} L.txt(L.nb(G['rho'], 2))` ; dans l’étude V2, p corrigée de `{python} L.txt(L.pval(G['rho_p']))` sur 2 tests, puis 0,055 au réexamen sur 14 tests, voir l’encadré ci-dessous). Le marché semblerait apprendre l’état de l’offre avant sa publication officielle.

Deux réserves : sans les années 2023-2026, le lien s’affaiblit (−0,27) et n’est plus significatif (p = 0,11) ; et une corrélation ne dit pas par quel canal l’information circule.

Autour des publications, le prix de New York ne bouge d’ailleurs pas plus que d’ordinaire. C’est cohérent avec une information déjà connue, au moins en partie.

## Peut-on prévoir le prix à 3, 6 ou 12 mois avec ces données ?

Chaque prévision utilise le bulletin réellement disponible à sa date, pas les chiffres révisés depuis.
""", """## Is the price ahead of the statistics?

The ICCO revises its estimates from one edition to the next. Over `{python} G['n_rev']` revisions, the price tended to **rise before** those moving towards a deficit, and fall before the others (rank correlation of `{python} L.txt(L.nb(G['rho'], 2))`; in the V2 study, adjusted p of `{python} L.txt(L.pval(G['rho_p']))` over 2 tests, then 0.055 at the re-examination over 14 tests, see the box below). The market would seem to learn the state of supply before its official publication.

Two reservations: without the years 2023–2026, the link weakens (−0.27) and is no longer significant (p = 0.11); and a correlation does not say through which channel the information travels.

Around publications, the New York price in fact moves no more than usual. This is consistent with information that is already known, at least in part.

## Can these data forecast the price 3, 6 or 12 months ahead?

Each forecast uses the bulletin actually available at its date, not figures revised since.
"""),
    C("V.tab_fondamentaux()"),
    note("Gain d’erreur face au benchmark le plus difficile, depuis 2022. Négatif : le modèle fait moins bien. Pente de la courbe : écart entre échéances proche et éloignée.", "Error gain against the hardest benchmark, since 2022. Negative: the model does worse. Curve slope: gap between near and distant contracts."),
    ("""**Aucun modèle fondamental ne bat un benchmark simple.** Expliquer une crise par un déficit, une fois le déficit connu, ne suffit pas à l’annoncer. La période depuis 2022 compte aussi moins de cinq fenêtres de 12 mois indépendantes : ce test a peu de puissance.

## Et le climat ?

132 variables climatiques ont été soumises au LASSO. Aucune n’est retenue de façon stable : voir l’[interprétation](interpretation.qmd).

La maladie du swollen shoot et l’orpaillage ne sont pas mesurés. Les stocks certifiés ICE, absents de l’étude V2, ont été testés ensuite par le laboratoire Cacao Fundamentals (voir plus haut).
""", """**No fundamental model beats a simple benchmark.** Explaining a crisis by a deficit, once the deficit is known, is not enough to announce it. The period since 2022 also contains fewer than five independent 12-month windows: this test has little power.

## What about the climate?

132 climate variables were submitted to the LASSO. None is kept consistently: see the [interpretation](interpretation.qmd).

Swollen shoot disease and illegal gold mining are not measured. ICE certified stocks, absent from the V2 study, were later tested by the Cacao Fundamentals lab (see above).
""")])

# ---------------------------------------------------------------------------------------------- Evaluation
P["evaluation"] = (("Évaluation des modèles", "Model evaluation"), ("Toutes les comparaisons, y compris les échecs", "Every comparison, including the failures"), [
    ("## Le bilan\n", "## The overall record\n"), C("V.tab_bilan()"),
    note("Un test est une combinaison de modèle, de cible et d’horizon. Réussite complète : battre tous les benchmarks depuis 2022, avec une p corrigée sous 5 %, et un gain déjà positif avant 2022.",
         "A test is a combination of model, target and horizon. Full success: beat every benchmark since 2022, with an adjusted p below 5%, and a gain that was already positive before 2022."),
    ("""Les trois conditions répondent à trois pièges : un benchmark trop facile, un succès dû au nombre d’essais, et un modèle qui ne marche que pendant une crise.

## Prévoir le rendement

Gain d’erreur depuis 2022, face au benchmark le plus difficile. Négatif : le modèle fait moins bien.
""", """The three conditions address three traps: a benchmark that is too easy, a success due to the number of attempts, and a model that only works during a crisis.

## Forecasting returns

Error gain since 2022, against the hardest benchmark. Negative: the model does worse.
"""),
    C("V.tab_tous('rendement')"),
    ("## Prévoir la volatilité\n", "## Forecasting volatility\n"), C("V.tab_tous('volatilite')"),
    note("Bleu : erreur plus faible que le meilleur benchmark. Orangé : erreur plus forte. Couleurs plafonnées à ±40 %.", "Blue: lower error than the best benchmark. Orange: higher error. Colours capped at ±40%."),
    ("""Plusieurs modèles de volatilité font mieux que les benchmarks depuis 2022. Pourquoi ne pas les déclarer gagnants ? Voici les six cas les plus proches de la réussite.
""", """Several volatility models do better than the benchmarks since 2022. Why not declare them winners? Here are the six cases closest to success.
"""),
    C("V.tab_dev_final()"),
    ("""Aucun ne passe sous 5 % après correction, et **tous faisaient moins bien qu’un benchmark avant 2022**. Les choisir aujourd’hui reviendrait à choisir après avoir vu le résultat. Ce sont des pistes à vérifier sur des données futures.

## Les mêmes modèles pendant trois épisodes

Gain sur la volatilité à 20 séances, face au HAR.
""", """None falls below 5% after correction, and **all did worse than a benchmark before 2022**. Choosing them today would mean choosing after seeing the result. They are leads to check on future data.

## The same models during three episodes

Gain on 20-session volatility, against the HAR.
"""),
    C("V.tab_crises()"),
    ("""Un modèle utile pendant la crise de 2023-2025 pouvait être nuisible en 2020-2021. C’est une raison de plus de rester prudent.

## Quels modèles restent dans la course ?

Le *model confidence set* écarte les modèles nettement moins bons que les autres. Ceux qui restent ne peuvent pas être départagés avec les données disponibles.
""", """A model that helped during the 2023–2025 crisis could do harm in 2020–2021. This is one more reason for caution.

## Which models are still in the running?

The *model confidence set* removes models that are clearly worse than the others. Those that remain cannot be told apart with the available data.
"""),
    C("V.tab_mcs()"),
    note("Volatilité, depuis 2022. Le tableau compare les séries temporelles, LASSO + OLS et les benchmarks.", "Volatility, since 2022. The table compares the time-series models, LASSO + OLS and the benchmarks."),
    ("## La méthode de base en détail\n", "## The baseline method in detail\n"), C("L.montrer(L.fig_gains())"),
    note("LASSO + OLS pour le rendement et la volatilité, Logistic LASSO pour le sens. Barres : intervalles à 95 % par bootstrap de blocs, coupés à −150 %. Les erreurs détaillées sont sur la page [Régression](regression.qmd).",
         "LASSO + OLS for return and volatility, Logistic LASSO for direction. Bars: 95% block-bootstrap intervals, cut at −150%. Detailed errors are on the [Regression](regression.qmd) page.")])

# ---------------------------------------------------------------------------------------------- Methode
PRINCIPE = ("""## Le principe : aucune information du futur

Une donnée n’est utilisée qu’après sa date de publication, réelle ou estimée avec prudence. Les modèles sont réestimés chaque année sur le passé seul, puis jugés sur l’année suivante. Des tests automatiques remplacent les données futures par des valeurs fausses et vérifient que les prévisions ne changent pas.

""", """## The principle: no information from the future

A data point is only used after its publication date, actual or cautiously estimated. Models are re-estimated each year on the past alone, then judged on the following year. Automated tests replace future data with wrong values and check that the forecasts do not change.

""")
FAMILLES = ("""
## Les autres familles de modèles

| Famille | Modèles | Ce qu’elle teste |
|---|---|---|
| Séries temporelles | AR, ARX, HAR-RV, HAR-RV-X, GARCH, EGARCH | Le passé du prix et de la volatilité suffit-il ? |
| Régimes | MS-AR, volatilité et HAR à régimes, mélange | Faut-il un modèle par état du marché ? |
| Fondamentaux | Solde mondial, stocks, pente de la courbe, moyenne de prévisions | L’offre et la demande aident-elles de 3 à 12 mois ? |
| Hybrides | Moyenne simple, poids inverses à l’erreur, poids optimaux | Combiner vaut-il mieux que choisir ? |

Les règles de chaque famille ont été écrites et datées avant ses calculs. Les corrections de Holm sont faites famille par famille.

## Limites
""", """
## The other model families

| Family | Models | What it tests |
|---|---|---|
| Time series | AR, ARX, HAR-RV, HAR-RV-X, GARCH, EGARCH | Is the past of price and volatility enough? |
| Regimes | MS-AR, regime volatility and HAR, blend | Is one model per market state needed? |
| Fundamentals | World balance, stocks, curve slope, average of forecasts | Do supply and demand help from 3 to 12 months? |
| Hybrids | Simple average, inverse-error weights, optimal weights | Is combining better than choosing? |

The rules for each family were written and dated before its computations. Holm corrections are applied family by family.

## Limits
""")
PLUS = ("""- **La période finale a servi plusieurs fois.** Chaque nouvelle famille a été évaluée sur 2022-2026, déjà connue. Les hybrides, construits en dernier à partir de modèles déjà jugés, sont donc exploratoires. Seules des données futures peuvent confirmer un modèle.
- **Un écart au plan.** Pour les hybrides à 120 séances, le minimum de prévisions passées a été abaissé de 700 à 600 avant tout résultat, car le seuil prévu était impossible à atteindre.
- **Fourchettes trop étroites en crise.** Leur couverture réelle est affichée sur la page [Prévision](prevision.qmd).
- **Pluie de 2026.** Les données CHIRPS indiquent un excès inhabituel en avril 2026, confirmé en partie seulement par les autres sources. Elles sont gardées telles quelles.
""", """- **The final period was used several times.** Each new family was evaluated on 2022–2026, already known. The hybrids, built last from models already judged, are therefore exploratory. Only future data can confirm a model.
- **One departure from the plan.** For hybrids at 120 sessions, the minimum number of past forecasts was lowered from 700 to 600 before any result, because the planned threshold could not be reached.
- **Ranges too narrow in a crisis.** Their actual coverage is shown on the [Forecasting](prevision.qmd) page.
- **Rainfall in 2026.** CHIRPS data show an unusual excess in April 2026, only partly confirmed by the other sources. They are kept as they are.
""")


def remplacer(s: str, a: str, b: str) -> str:
    assert s.count(a) == 1, a
    return s.replace(a, b)


_m = BASE["methode"][2]


def finir(l: int) -> str:
    s = _m[-1][l]
    s = remplacer(s, ("\n## Limites\n", "\n## Limits\n")[l], FAMILLES[l])
    s = remplacer(s, ("## Spécification\n", "## Specification\n")[l], ("## Spécification du LASSO + OLS\n", "## LASSO + OLS specification\n")[l])
    ancre = ("- **Peu de fenêtres longues.**", "- **Few long windows.**")[l]
    s = remplacer(s, ancre, PLUS[l] + ancre)
    s = remplacer(s, ("aux points 19 et 20 de", "in points 19 and 20 of")[l], ("aux points 19 à 27 de", "in points 19 to 27 of")[l])
    return remplacer(s, ("Les résultats sont dans `outputs/metriques/lasso_*.csv`", "Results are in `outputs/metriques/lasso_*.csv`")[l],
                     ("Les autres familles sont dans les scripts 59 à 64. Les résultats sont dans `outputs/metriques/`", "The other families are in scripts 59 to 64. Results are in `outputs/metriques/`")[l])


P["methode"] = (("Méthodologie", "Methodology"), ("Comment les résultats sont obtenus, et leurs limites", "How the results are obtained, and their limits"),
                [(PRINCIPE[0] + remplacer(_m[0][0], "## Les résultats tiennent-ils", "## Les résultats du LASSO tiennent-ils"),
                  PRINCIPE[1] + remplacer(_m[0][1], "## Do the results hold", "## Do the LASSO results hold"))] + _m[1:-1] + [(finir(0), finir(1))])
