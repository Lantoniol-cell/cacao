"""Textes du site, en francais et en anglais. Chaque bloc est un couple (FR, EN).

Les chiffres cites viennent de F = L.faits() ou des tableaux de _lib.py, qui lisent outputs/metriques.
"""
DEPOT = "https://github.com/Lantoniol-cell/cacao"


def code(expr: str) -> str:
    return f"```{{python}}\n{expr}\n```\n"


def C(expr: str) -> tuple[str, str]:
    return code(expr), code(expr)


def note(fr: str, en: str) -> tuple[str, str]:
    return f"::: {{.legende}}\n{fr}\n:::\n", f"::: {{.legende}}\n{en}\n:::\n"


P = {}

# ---------------------------------------------------------------------------------------------- 1. Synthese
P["index"] = (("Qu’est-ce qui fait bouger le prix du cacao ?", "What moves the price of cocoa?"),
              ("Sélection de variables par LASSO et régression linéaire, 2005-2026", "LASSO variable selection and linear regression, 2005–2026"), [
    ("""::: {.reponse}
Parmi `{python} L.nb(F['n_cand'], 0)` variables économiques, financières, climatiques, géopolitiques et agricoles, aucune ne permet de prévoir de façon fiable le prix du cacao. Sa volatilité est en partie prévisible, mais grâce à son propre passé.
:::
""", """::: {.reponse}
Among `{python} L.nb(F['n_cand'], 0)` economic, financial, climatic, geopolitical and agricultural variables, none reliably forecasts the price of cocoa. Its volatility is partly predictable, but from its own past.
:::
"""),
    ("""## La question

Quels facteurs expliquent le prix du cacao et aident à le prévoir ? L’analyse principale porte sur le **rendement** futur : de combien le prix va-t-il bouger, de 1 à 120 séances à l’avance ? Deux analyses complémentaires, avec leurs propres modèles, portent sur le **sens** (hausse ou baisse ?) et sur la **volatilité** (avec quelle agitation ?). Ce sont trois problèmes différents : leurs résultats ne sont jamais mélangés.

## La méthode en bref

1. Le **LASSO** trie les variables : il met à zéro celles qui n’aident pas.
2. Une **régression linéaire (OLS)** mesure ensuite l’effet de celles qui restent.
3. Chaque prévision porte sur une année que le modèle n’a pas vue. La période 2022-2026, qui contient la crise de 2024, sert d’examen final.
4. Un modèle n’est dit performant que s’il bat **tous** ses points de comparaison simples, comme « le prix ne bouge pas ».

## Les résultats
""", """## The question

Which factors explain the price of cocoa and help predict it? The main analysis is about the future **return**: how far will the price move, from 1 to 120 trading sessions ahead? Two complementary analyses, with their own models, cover its **direction** (up or down?) and its **volatility** (how turbulent will it be?). These are three different problems: their results are never mixed.

## The method in brief

1. The **LASSO** sorts the variables: it sets to zero those that do not help.
2. A **linear regression (OLS)** then measures the effect of those that remain.
3. Every forecast is for a year the model has not seen. The 2022–2026 period, which contains the 2024 crisis, is the final exam.
4. A model is only called successful if it beats **all** its simple benchmarks, such as “the price does not move”.

## The results
"""),
    (code("""L.chiffres([
  (f"{F['n_ok_r']} / {F['n_r']}", "modèle de rendement bat ses benchmarks sur 2022-2026. Analyses complémentaires : " + f"{F['n_ok'] - F['n_ok_r']} / {F['n_modeles'] - F['n_r']}"),
  (f"{F['n_rob']} / {F['n_cand']}", "variable robuste, et seulement pour la volatilité : la volatilité passée du cacao sur 60 séances"),
  (L.pc(F['har20']), "de la volatilité à 20 séances expliquée hors échantillon par le modèle de référence HAR, contre " + L.pc(F['ols20']) + " pour LASSO + OLS"),
])"""), code("""L.chiffres([
  (f"{F['n_ok_r']} / {F['n_r']}", "return models beat their benchmarks over 2022–2026. Complementary analyses: " + f"{F['n_ok'] - F['n_ok_r']} / {F['n_modeles'] - F['n_r']}"),
  (f"{F['n_rob']} / {F['n_cand']}", "robust variable, and only for volatility: cocoa’s own past volatility over 60 sessions"),
  (L.pc(F['har20']), "of 20-session volatility explained out of sample by the HAR reference model, against " + L.pc(F['ols20']) + " for LASSO + OLS"),
])""")),
    C("L.montrer(L.fig_gains())"),
    note("Chaque point est la réduction d’erreur du modèle face à son benchmark le plus difficile ; à gauche de zéro, le modèle fait moins bien. Barres : intervalles à 95 % par bootstrap de blocs, coupés à −150 %. Erreur quadratique, ou perte logarithmique pour le sens.",
         "Each dot is the model’s error reduction against its hardest benchmark; left of zero, the model does worse. Bars: 95% block-bootstrap intervals, cut at −150%. Squared error, or logarithmic loss for direction."),
    ("""## Quels facteurs comptent ?

- **Établi :** la volatilité passée du cacao annonce sa volatilité des jours suivants.
- **Indice seulement :** les taux courts américains, le rendement passé du cacao et l’action Lindt reviennent plus souvent que par hasard dans les modèles de rendement, mais sans améliorer les prévisions.
- **Lié au prix, sans le prévoir :** les positions des fonds bougent en même temps que le prix. Le lien vaut pour la même période et n’est pas confirmé sur un échantillon séparé.
- **Non démontré :** climat, géopolitique, biodiversité, production, coûts et demande.

La page [Interprétation](interpretation.qmd) détaille chaque famille.

## Quelle confiance accorder à ces résultats ?

Le résultat négatif est cohérent : il tient pour tous les horizons, toutes les variantes testées et des prix réellement négociables. Il ne prouve pas que le climat ou l’offre sont sans effet sur le cacao. Il dit que ces données publiques, une fois publiées, **n’ont pas aidé à prévoir** le prix avec un modèle linéaire, peut-être parce que le marché les a déjà intégrées. Un signal faible a aussi pu passer inaperçu : le [test de puissance](methode.qmd#quelle-taille-de-signal-peut-on-détecter) montre que la méthode repère bien les effets nets, mais souvent pas les petits, surtout à long horizon.
""", """## Which factors matter?

- **Established:** cocoa’s past volatility signals its volatility over the following days.
- **Only a hint:** US short-term rates, cocoa’s own past return and the Lindt share appear in the return models more often than chance, but without improving the forecasts.
- **Related to the price, without predicting it:** managed-money positions move together with the price. The link holds within the same period and is not confirmed on a separate sample.
- **Not demonstrated:** climate, geopolitics, biodiversity, production, costs and demand.

The [Interpretation](interpretation.qmd) page covers each family.

## How reliable are these results?

The negative result is consistent: it holds at every horizon, in every variant tested and with prices that can actually be traded. It does not prove that climate or supply have no effect on cocoa. It says that these public data, once published, **did not help forecast** the price with a linear model, perhaps because the market had already absorbed them. A weak signal may also have gone unnoticed: the [power test](methode.qmd#how-large-must-a-signal-be-to-be-detected) shows that the method finds clear effects but often misses small ones, especially at long horizons.
""")])

# ---------------------------------------------------------------------------------------------- 2. Donnees
P["donnees"] = (("Données et variables", "Data and variables"), ("251 séries publiques, réparties en 8 familles", "251 public series in 8 families"), [
    ("""Le jeu de données suit le contrat à terme de cacao de New York (CC=F), séance par séance, du 3 janvier 2005 au 3 novembre 2026. Il compte 328 colonnes, mais **toutes ne sont pas des variables explicatives** : 251 le sont, 19 sont des cibles, 8 des contrôles et 50 des séries de robustesse. Les 251 séries donnent 287 variables candidates, car les prix sont mesurés sur plusieurs fenêtres.
""", """The dataset follows the New York cocoa futures contract (CC=F), session by session, from 3 January 2005 to 3 November 2026. It has 328 columns, but **not all of them are explanatory variables**: 251 are, 19 are targets, 8 are controls and 50 are robustness series. The 251 series give 287 candidate variables, because prices are measured over several windows.
"""),
    C("L.montrer(L.fig_prix())"),
    note("Prix de clôture de CC=F (Yahoo Finance). Période finale en beige.", "CC=F closing price (Yahoo Finance). Final period in beige."),
    ("## Les huit familles\n", "## The eight families\n"), C("L.tab_donnees()"),
    note("Une donnée n’entre dans le modèle qu’après sa date de publication, strictement avant la séance. Certains délais sont des hypothèses prudentes. Seul le passé du cacao lui-même inclut la clôture du jour de la prévision.",
         "A data point only enters the model after its publication date, strictly before the session. Some lags are cautious assumptions. Only cocoa’s own past includes the close of the forecast day."),
    ("""## Qualité des données

L’audit a vérifié les dates, les doublons, les manquants et l’alignement des cibles. Cinq points comptent pour lire les résultats :

- **Séries tardives.** La pluie ERA5 commence en 2008 et la presse sur le cacao en 2017. Une série n’est utilisée que si 70 % de l’entraînement est couvert : la presse reste donc exclue.
- **Incendies.** Les données de 2026 manquent.
- **Variables très proches.** Quand deux variables sont corrélées à plus de 95 %, une seule est gardée. Avec le filtre de couverture, 14 des 287 candidates ne sont jamais testées. La colinéarité restante est mesurée sur la page [Régression](regression.qmd).
- **Données révisées.** FAOSTAT et l’indice El Niño sont pris dans leur version actuelle, pas celle connue à l’époque.
- **Changements de contrat.** CC=F passe d’un contrat au suivant : 106 jours de saut portent 9 % de la variance des rendements. Un test avec des prix négociables contrôle cet effet.

## Dictionnaire des séries
""", """## Data quality

The audit checked dates, duplicates, missing values and target alignment. Five points matter when reading the results:

- **Late series.** ERA5 rainfall starts in 2008 and cocoa news in 2017. A series is only used if it covers 70% of the training data, so cocoa news stays excluded.
- **Fires.** The 2026 data are missing.
- **Near-duplicates.** When two variables are more than 95% correlated, only one is kept. Together with the coverage filter, 14 of the 287 candidates are never tested. Remaining collinearity is measured on the [Regression](regression.qmd) page.
- **Revised data.** FAOSTAT and the El Niño index are used in their current version, not the one known at the time.
- **Contract changes.** CC=F switches from one contract to the next: 106 jump days carry 9% of return variance. A test with tradable prices controls for this.

## Series dictionary
"""),
    C("L.dictionnaire()")])


# ---------------------------------------------------------------------------------------------- 3. Selection
def onglets(l: int) -> str:
    noms = {"rendement": ("Rendement", "Return"), "volatilite": ("Volatilité", "Volatility")}
    s = "::: {.panel-tabset}\n"
    for c, h in (("rendement", 20), ("rendement", 60), ("volatilite", 5), ("volatilite", 20)):
        s += f"\n### {noms[c][l]} {h}\n\n" + code(f"L.montrer(L.fig_lambda('{c}', {h}))") + "\n" + code(f"L.montrer(L.fig_chemin('{c}', {h}))")
    return s + "\n:::\n"


def deux(l: int) -> str:
    a, b = (("Rendements (principal)", "Volatilité"), ("Returns (main)", "Volatility"))[l]
    return (f"::: {{.panel-tabset}}\n\n### {a}\n\n" + code("L.montrer(L.fig_frequence('rendement'))")
            + f"\n### {b}\n\n" + code("L.montrer(L.fig_frequence('volatilite'))") + "\n:::\n")


P["selection"] = (("Sélection des variables par LASSO", "LASSO variable selection"),
                  ("Quelles variables survivent, et est-ce plus que du hasard ?", "Which variables survive, and is it more than chance?"), [
    ("""Avec 287 variables, une régression classique trouverait toujours des liens, même dans du bruit. Le LASSO ajoute une **pénalité λ** : chaque variable doit « payer » sa place. Plus λ est fort, plus les coefficients tombent à zéro. On choisit λ en testant sur des années postérieures à celles d’entraînement, jamais par un tirage au hasard.

## Combien de variables sont retenues ?
""", """With 287 variables, an ordinary regression would always find links, even in noise. The LASSO adds a **penalty λ**: each variable must “pay” for its place. The stronger λ, the more coefficients fall to zero. λ is chosen by testing on periods that come after the training period, never by random splitting.

## How many variables are kept?
"""),
    C("L.montrer(L.fig_nombre())"),
    note("Sur 287 candidates, dont 273 passent au moins une fois les filtres de qualité. Zéro veut dire que la meilleure prévision trouvée est la simple moyenne du passé.",
         "Out of 287 candidates, 273 of which pass the quality filters at least once. Zero means the best forecast found is simply the past average."),
    ("""Pour le rendement à une séance, le LASSO ne garde **jamais** aucune variable. Quand il en garde à 60 ou 120 séances, leur nombre change fortement d’une année à l’autre. Une relation économique solide devrait être plus constante.

## Le choix de la pénalité

La première courbe montre l’erreur de validation pour chaque λ ; la seconde, l’entrée progressive des variables quand λ baisse. Ces graphiques utilisent tout l’échantillon et servent d’illustration.
""", """For the one-session return, the LASSO **never** keeps any variable. When it keeps some at 60 or 120 sessions, their number changes sharply from year to year. A solid economic relationship should be more constant.

## Choosing the penalty

The first curve shows the validation error for each λ; the second shows variables entering as λ falls. These charts use the full sample and are for illustration.
"""),
    (onglets(0), onglets(1)),
    ("""## Quelles variables reviennent le plus souvent ?

Le LASSO est relancé pour chaque année de test, de 2010 à 2026. Une variable est **stable** si elle est retenue au moins 80 % du temps. On la compare aussi à un **seuil de bruit** : la même procédure avec une cible décalée dans le temps, qui n’a plus de lien avec les variables. Une barre foncée dépasse ce seuil.
""", """## Which variables come back most often?

The LASSO is rerun for each test year, from 2010 to 2026. A variable is **stable** if it is kept at least 80% of the time. It is also compared with a **noise threshold**: the same procedure with a target shifted in time, which no longer has any link with the variables. A dark bar is above that threshold.
"""),
    (deux(0), deux(1)),
    ("""## Et si le LASSO choisissait entre des variables jumelles ?

Être sélectionnée ne veut pas dire être importante. Entre des variables très corrélées, le LASSO en garde souvent une seule, un peu au hasard : chacune peut alors paraître instable alors que le facteur qu’elles partagent ne l’est pas. On refait donc le calcul par **groupe** de variables corrélées à 70 % ou plus. Un groupe compte comme retenu dès qu’un de ses membres l’est.

On change aussi les fenêtres. Les fenêtres **croissantes** gardent tout le passé et se ressemblent donc beaucoup ; les fenêtres **glissantes** de 10 ans se recouvrent moins.
""", """## What if the LASSO picks between twin variables?

Being selected does not mean being important. Among highly correlated variables, the LASSO often keeps only one, somewhat arbitrarily: each may then look unstable even though the factor they share is not. The calculation is therefore repeated by **group** of variables correlated at 70% or more. A group counts as kept as soon as one of its members is.

The windows change too. **Expanding** windows keep the whole past and are therefore very similar; **rolling** 10-year windows overlap less.
"""),
    C("L.tab_groupes()"),
    note("Pour chaque cible, les trois groupes les plus souvent retenus. Analyse complémentaire, ajoutée après les premiers résultats.", "For each target, the three most frequently kept groups. Complementary analysis, added after the first results."),
    ("""Le regroupement ne change pas la conclusion : pour les rendements, **aucun groupe n’est stable**. Le choix entre variables jumelles n’explique donc pas l’instabilité observée. Les taux courts et l’action Lindt reviennent même moins souvent avec des fenêtres glissantes. Pour la volatilité, la volatilité passée du cacao reste stable à 5 séances dans les deux cas.
""", """Grouping does not change the conclusion: for returns, **no group is stable**. The choice between twin variables therefore does not explain the instability observed. Short-term rates and the Lindt share even come back less often with rolling windows. For volatility, cocoa’s past volatility remains stable at 5 sessions in both cases.
"""),
    ("""## Répartition entre familles

Le climat compte 132 variables, la production 9 : comparer des nombres bruts avantagerait le climat. On compare donc la **part des variables retenues** dans chaque famille.
""", """## Distribution across families

Climate has 132 variables and production 9: comparing raw counts would favour climate. We therefore compare the **share of variables kept** within each family.
"""),
    C("L.montrer(L.fig_familles())"),
    note("Un point brun à gauche du point gris signifie que la famille est retenue moins souvent que si la cible était du bruit.",
         "A brown dot to the left of the grey one means the family is kept less often than if the target were noise."),
    ("## Comparaison complète avec le bruit\n", "## Full comparison with noise\n"), C("L.tab_bruit()")])

# ---------------------------------------------------------------------------------------------- 4. Regression
P["regression"] = (("Résultats de la régression linéaire", "Linear regression results"),
                   ("Coefficients, incertitude et prévision hors échantillon", "Coefficients, uncertainty and out-of-sample forecasts"), [
    ("""Les variables retenues par le LASSO entrent dans une régression linéaire. Un coefficient se lit comme l’effet d’une hausse d’un **écart-type** de la variable, ce qui met toutes les variables sur la même échelle.

## Bien expliquer le passé n’est pas prévoir

À 120 séances, `{python} F['k_in']` variables expliquent `{python} L.txt(L.pc(F['r2_in']))` des rendements **passés**. Sur la période finale, le même procédé donne une erreur quadratique **supérieure** de `{python} L.txt(L.pc(-F['r2_out']))` à celle de la simple moyenne historique. C’est la signature du surapprentissage.
""", """The variables kept by the LASSO enter a linear regression. A coefficient reads as the effect of a one **standard deviation** rise in the variable, which puts all variables on the same scale.

## Explaining the past is not forecasting

At 120 sessions, `{python} F['k_in']` variables explain `{python} L.txt(L.pc(F['r2_in']))` of **past** returns. Over the final period, the same procedure gives a squared error `{python} L.txt(L.pc(-F['r2_out']))` **higher** than the simple historical mean. This is the signature of overfitting.
"""),
    C("L.montrer(L.fig_r2())"),
    ("""## Les coefficients valides

Choisir les variables et calculer leurs valeurs p sur les mêmes données donne des résultats trop beaux. Ici, les variables sont choisies sur 2005-2015 et leurs effets mesurés sur 2016-2026 : ces valeurs p restent **valides après la sélection**.
""", """## Valid coefficients

Choosing variables and computing their p-values on the same data gives results that look too good. Here, variables are chosen on 2005–2015 and their effects measured on 2016–2026: these p-values remain **valid after selection**.
"""),
    (code("""c = L.lire("lasso_coefficients")
L.montrer(L.fig_coefficients(c[(c.inference == "valide") & (c.cible == "rendement")].sort_values(["horizon", "p"]),
                   "Analyse principale, rendements : quatre variables retenues, une seule significative", "Effet d’un écart-type (rendement log.)"))"""),
     code("""c = L.lire("lasso_coefficients")
L.montrer(L.fig_coefficients(c[(c.inference == "valide") & (c.cible == "rendement")].sort_values(["horizon", "p"]),
                   "Main analysis, returns: four variables kept, only one significant", "Effect of one s.d. (log return)"))""")),
    ("""Cette seule variable significative, le rendement agricole en République dominicaine, n’est retenue que 3 années sur 17. C’est un bon exemple de ce qu’une valeur p seule peut faire croire.
""", """That single significant variable, crop yield in the Dominican Republic, is only kept in 3 years out of 17. It is a good example of what a p-value alone can suggest.
"""),
    (code("""c = L.lire("lasso_coefficients")
L.montrer(L.fig_coefficients(c[(c.inference == "valide") & (c.cible == "volatilite")].sort_values(["horizon", "p"]),
                   "Analyse complémentaire, volatilité : l’effet de la volatilité passée est net à 5, 20 et 60 séances", "Effet d’un écart-type (log de la volatilité)"))"""),
     code("""c = L.lire("lasso_coefficients")
L.montrer(L.fig_coefficients(c[(c.inference == "valide") & (c.cible == "volatilite")].sort_values(["horizon", "p"]),
                   "Complementary analysis, volatility: past volatility has a clear effect at 5, 20 and 60 sessions", "Effect of one s.d. (log volatility)"))""")),
    note("Barres : intervalles à 95 %, erreurs de Newey-West. En brun : p corrigée sous 5 %.", "Bars: 95% intervals, Newey-West errors. Brown: adjusted p below 5%."),
    ("""Une hausse d’un écart-type de la volatilité passée va avec une volatilité à 5 séances plus élevée d’environ `{python} L.txt(L.pc(F['effet_vol']))`. Trois variables météo sont aussi significatives à 60 séances, mais elles restent exploratoires : le LASSO ne les retient pas de façon stable, et l’effet de la température maximale en Équateur change même de signe entre 2005-2015 (colonne LASSO) et 2016-2026 (colonne OLS).

""" + code("L.tab_coefficients('valide')") + """
::: {.callout-note collapse="true"}
## Coefficients exploratoires, sur tout l’échantillon

Ces valeurs p sont **trop optimistes**, car les mêmes données ont servi à choisir les variables. À lire comme une description.

""" + code("L.tab_coefficients('exploratoire')") + ":::\n",
     """A one standard deviation rise in past volatility goes with 5-session volatility about `{python} L.txt(L.pc(F['effet_vol']))` higher. Three weather variables are also significant at 60 sessions, but they remain exploratory: the LASSO does not keep them consistently, and the effect of maximum temperature in Ecuador even changes sign between 2005–2015 (LASSO column) and 2016–2026 (OLS column).

""" + code("L.tab_coefficients('valide')") + """
::: {.callout-note collapse="true"}
## Exploratory coefficients, full sample

These p-values are **too optimistic**, because the same data were used to choose the variables. Read them as a description.

""" + code("L.tab_coefficients('exploratoire')") + ":::\n"),
    ("""## Performance sur la période finale, 2022-2026

### Analyse principale : rendements

Erreur moyenne (RMSE) ; la plus faible est en gras.
""", """## Performance over the final period, 2022–2026

### Main analysis: returns

Average error (RMSE); the lowest is in bold.
"""),
    C("L.tab_performance('rendement')"),
    ("""### Analyse complémentaire : volatilité

Erreur sur le logarithme de la volatilité. Le **HAR** est une régression sur trois volatilités passées (5, 20 et 60 séances).
""", """### Complementary analysis: volatility

Error on log volatility. The **HAR** is a regression on three past volatilities (5, 20 and 60 sessions).
"""),
    C("L.tab_performance('volatilite')"),
    ("""Sur cette période, le LASSO bat la moyenne historique, mais pas les modèles fondés sur la seule volatilité passée. En cherchant parmi 287 variables, il ne garde le plus souvent qu’une des trois volatilités utiles.

### Analyse complémentaire : sens du prix

Une régression logistique avec la même pénalité, adaptée à une réponse « hausse ou baisse ». La mesure est la perte logarithmique ; plus elle est basse, mieux c’est.
""", """Over this period, the LASSO beats the historical mean, but not the models based on past volatility alone. Searching through 287 variables, it usually keeps only one of the three useful volatilities.

### Complementary analysis: price direction

A logistic regression with the same penalty, suited to an “up or down” answer. The measure is the logarithmic loss; lower is better.
"""),
    C("L.tab_performance('sens')"),
    ("""Le modèle ne retient aucune variable, sauf certaines années à 60 séances, toutes avant 2022. Il revient donc à annoncer la fréquence historique des hausses, d’où des pertes égales.

## Diagnostics
""", """The model keeps no variable, except in some years at 60 sessions, all before 2022. It therefore amounts to announcing the historical frequency of rises, hence the equal losses.

## Diagnostics
"""),
    C("L.tab_diagnostics()"),
    note("Les cibles se chevauchent d’un jour à l’autre, d’où un Durbin-Watson proche de zéro. Les erreurs de Newey-West en tiennent compte ; les degrés de liberté sont comptés en fenêtres indépendantes. Le R² ajusté, lui, compte toutes les séances : il reste donc optimiste. Un modèle sans variable retenue n’apparaît pas.",
         "Targets overlap from one day to the next, hence a Durbin-Watson close to zero. Newey-West errors account for this; degrees of freedom are counted in independent windows. The adjusted R², however, counts every session, so it remains optimistic. Models with no variable kept are not shown.")])

# ---------------------------------------------------------------------------------------------- 5. Interpretation
def lecture(l: int) -> str:
    return ("### Lecture économique\n\n", "### Economic reading\n\n")[l] + code("L.lectures()")


P["interpretation"] = (("Interprétation économique", "Economic interpretation"),
                       ("Ce que les résultats disent du marché, et ce qu’ils ne disent pas", "What the results say about the market, and what they do not"), [
    ("""## Les variables les plus souvent retenues

Le tableau montre toutes les variables retenues au moins 5 années pour un même objectif de rendement ou de volatilité. « Robuste » demande quatre conditions à la fois : stabilité, fréquence au-dessus du bruit, signe constant et significativité valide.
""", """## The most frequently kept variables

The table shows every variable kept in at least 5 years for the same return or volatility target. “Robust” requires four conditions at once: stability, frequency above noise, constant sign and valid significance.
"""),
    C("L.tab_interpretation()"),
    (lecture(0), lecture(1)),
    ("""Les coefficients ne classent pas l’importance économique : ils dépendent de l’échelle choisie, des autres variables retenues et de l’incertitude. Aucun ne prouve une cause.

## Les familles comparées
""", """Coefficients do not rank economic importance: they depend on the chosen scale, on the other variables kept and on uncertainty. None of them proves a cause.

## Families compared
"""),
    C("L.tab_verdict()"),
    note("Variables testées : variables entrées dans le LASSO au moins une année, soit 273 des 287 candidates ; les 14 autres ont été écartées chaque année par le prétraitement (corrélation supérieure à 0,95 ou données insuffisantes), d’où 125 variables climatiques ici contre 132 candidates sur la page Données. Taux : part des variables de la famille retenues, sur l’ensemble des années et des horizons. Bruit : même calcul avec une cible décalée. Seules les variables disponibles au moins 8 années sont comptées comme meilleures variables.",
         "Variables tested: variables that entered the LASSO in at least one year, i.e. 273 of the 287 candidates; the other 14 were removed every year by preprocessing (correlation above 0.95 or insufficient data), hence 125 climate variables here against 132 candidates on the Data page. Rate: share of the family’s variables kept, over all years and horizons. Noise: same calculation with a shifted target. Only variables available in at least 8 years can be listed as most frequent."),
    ("""- **Marchés et finance** est la seule famille au-dessus du bruit, de peu, et surtout grâce au passé du cacao lui-même.
- **Climat, production, biodiversité** ne dépassent pas le bruit. Les données de production sont annuelles et publiées tard ; la météo est suivie par tous les acteurs du marché. Une information déjà connue peut être déjà dans le prix.
- **Géopolitique** : les indices mondiaux ou nationaux captent sans doute mal les décisions propres au cacao, comme le prix garanti aux planteurs.
- **Coûts, demande** : rien de stable. L’action Lindt revient pour les rendements à 60 séances, sans gain de prévision.
- **Investisseurs** : leurs positions ne prévoient pas le prix, mais elles l’accompagnent, comme on le voit ci-dessous.

Ces explications sont des **hypothèses** compatibles avec les résultats ; l’étude ne les teste pas.

## Expliquer n’est pas prévoir : l’analyse sur la même période

On relie ici le rendement du cacao sur 20 séances aux variations des facteurs pendant ces **mêmes** 20 séances environ. Ce n’est pas une prévision : il faudrait déjà connaître ces variations.
""", """- **Markets and finance** is the only family above noise, only just, and mainly because of cocoa’s own past.
- **Climate, production, biodiversity** do not exceed noise. Production data are annual and published late; the weather is watched by every market participant. Information that is already known may already be in the price.
- **Geopolitics**: global or national indices probably capture cocoa-specific decisions poorly, such as the price guaranteed to farmers.
- **Costs, demand**: nothing stable. The Lindt share comes back for 60-session returns, without any forecasting gain.
- **Investors**: their positions do not predict the price, but they move with it, as shown below.

These explanations are **hypotheses** consistent with the results; the study does not test them.

## Explaining is not forecasting: the same-period analysis

Here the 20-session cocoa return is related to changes in the factors over roughly the **same** 20 sessions. This is not a forecast: those changes would already have to be known.
"""),
    (code("""c = L.lire("lasso_coefficients")
L.montrer(L.fig_coefficients(c[(c.inference == "exploratoire") & (c.cible == "contemporain")].sort_values("p"),
                   "Même période : les positions des fonds ont le lien le plus net avec le prix", "Effet d’un écart-type (rendement log.)"))"""),
     code("""c = L.lire("lasso_coefficients")
L.montrer(L.fig_coefficients(c[(c.inference == "exploratoire") & (c.cible == "contemporain")].sort_values("p"),
                   "Same period: managed-money positions have the clearest link with the price", "Effect of one s.d. (log return)"))""")),
    note("Inférence exploratoire, sur tout l’échantillon : valeurs p optimistes.", "Exploratory inference, full sample: optimistic p-values."),
    ("""Quand les fonds augmentent leur position nette d’un écart-type, le cacao gagne environ `{python} L.txt(L.pc(F['cftc'], 1))` sur la même période. Trois réserves :

- la causalité peut aller dans les deux sens, car des fonds suivent les tendances et achètent ce qui monte déjà ;
- le lien **n’est pas confirmé** par l’inférence valide : sur 2005-2015, le LASSO retient à la place la position des producteurs, dont l’effet n’est plus significatif après correction ;
- hors échantillon, cette analyse n’explique rien de plus que la moyenne (R² de `{python} L.txt(L.pc(F['r2_cont'], 1))`).

## Robuste ou exploratoire ?

| Constat | Niveau de preuve |
|---|---|
| La volatilité du cacao persiste | **Robuste** à 5 séances ; même sens à 20 et 60 séances |
| Les facteurs publics testés n’améliorent pas la prévision du prix | **Constant** dans tous les tests, pour ces données et des modèles linéaires |
| Taux courts, baisse après une forte hausse, action Lindt | Exploratoire |
| Positions des fonds et prix bougent ensemble | Exploratoire, sans sens de causalité |
| Effet de la météo, de la production ou de la géopolitique sur le prix | Non démontré, ni exclu |
""", """When managed money raises its net position by one standard deviation, cocoa gains about `{python} L.txt(L.pc(F['cftc'], 1))` over the same period. Three reservations:

- causality may run both ways, since some funds follow trends and buy what is already rising;
- the link is **not confirmed** by valid inference: on 2005–2015, the LASSO keeps the producers’ position instead, whose effect is no longer significant after correction;
- out of sample, this analysis explains nothing beyond the mean (R² of `{python} L.txt(L.pc(F['r2_cont'], 1))`).

## Robust or exploratory?

| Finding | Level of evidence |
|---|---|
| Cocoa volatility persists | **Robust** at 5 sessions; same direction at 20 and 60 sessions |
| The public factors tested do not improve price forecasts | **Consistent** across all tests, for these data and linear models |
| Short-term rates, fall after a strong rise, Lindt share | Exploratory |
| Managed-money positions and price move together | Exploratory, no causal direction |
| Effect of weather, production or geopolitics on the price | Not demonstrated, nor ruled out |
""")])

# ---------------------------------------------------------------------------------------------- 6. Methode
P["methode"] = (("Robustesse et méthode", "Robustness and method"), ("Comment les résultats sont obtenus, et leurs limites", "How the results are obtained, and their limits"), [
    ("""## Les résultats tiennent-ils si l’on change la méthode ?

Gain d’erreur face à la moyenne historique (rendements) ou au HAR (volatilité), sur 2022-2026. Négatif : le modèle fait moins bien.
""", """## Do the results hold when the method changes?

Error gain against the historical mean (returns) or the HAR (volatility), over 2022–2026. Negative: the model does worse.
"""),
    C("L.tab_robustesse()"),
    note("« Prix négociables » : rendements d’un contrat réellement détenu, sans faux sauts de changement de contrat (calcul sur données Bloomberg sous licence ; seuls les résultats agrégés sont publiés). Pour les rendements, un gain de 0 % signifie en général qu’aucune variable n’est retenue.",
         "“Tradable prices”: returns on a contract actually held, without false jumps at contract changes (computed on licensed Bloomberg data; only aggregate results are published). For returns, a 0% gain generally means no variable is kept."),
    ("""Aucune variante ne change la conclusion.

## Quelle taille de signal peut-on détecter ?

Ne rien trouver ne suffit pas : encore faut-il que la méthode soit capable de trouver. On garde les vraies variables, mais on **simule** une cible qui contient un effet connu, puis on regarde si le LASSO le retrouve. Le tableau donne la part des 200 essais où la variable, ou une variable du même groupe, est retenue.
""", """No variant changes the conclusion.

## How large must a signal be to be detected?

Finding nothing is not enough: the method must also be able to find something. The real variables are kept, but a target containing a known effect is **simulated**, and we check whether the LASSO recovers it. The table gives the share of the 200 trials in which the variable, or one from the same group, is kept.
"""),
    C("L.tab_puissance()"),
    note("Cibles simulées, utilisées seulement pour tester la méthode. R² vrai : part de la variance due à l’effet introduit.", "Simulated targets, used only to test the method. True R²: share of variance due to the effect introduced."),
    ("""À 5 séances, un effet qui explique 5 % de la variance est presque toujours trouvé. À 60 séances, il est manqué environ quatre fois sur cinq. L’absence de résultat écarte donc un effet net d’une seule variable à court terme, mais **pas un effet faible à long horizon**.

## Spécification

| Étape | Choix |
|---|---|
| Cible principale | Rendement logarithmique à 1, 5, 20, 60 et 120 séances (LASSO puis OLS) |
| Cibles complémentaires | Sens aux mêmes horizons (Logistic LASSO) ; logarithme de la volatilité à 5, 20, 60 et 120 séances (LASSO puis OLS) |
| Prétraitement | Appris sur l’entraînement seul : bornes aux centiles 0,5 et 99,5, médiane pour les manquants, centrage-réduction, filtre de corrélation à 0,95 |
| Choix de λ | 60 valeurs ; 5 découpes chronologiques internes ; erreur minimale |
| Validation | Une année de test à la fois, fenêtre croissante ; développement 2010-2021, période finale 2022-2026 |
| Écart | h séances entre entraînement et test, pour qu’aucune cible d’entraînement ne déborde sur le test |
| Benchmarks | Rendements : marche aléatoire, moyenne historique. Sens : fréquence historique. Volatilité : moyenne, volatilité passée, HAR |
| Réussite | Battre tous les benchmarks sur la période finale, p de Holm sous 5 % sur 14 modèles, et gain positif en développement |
| Incertitude | Bootstrap par blocs (2 000 tirages), erreurs de Newey-West, Benjamini-Hochberg |
| Seuil de bruit | 50 décalages circulaires de la cible |

## Limites

- **La période finale n’est pas totalement vierge.** Une version précédente du projet, fondée sur des arbres de décision, avait déjà été évaluée sur 2010-2026. Les règles du LASSO ont été écrites après ces résultats, mais avant tout calcul du LASSO.
- **Peu de fenêtres longues.** À 120 séances, 2022-2026 ne contient que 9 périodes indépendantes.
- **Modèles linéaires.** Un effet de seuil, comme une sécheresse extrême, peut leur échapper.
- **Facteurs absents de l’étude V2.** Maladie du swollen shoot, prix garantis aux planteurs et orpaillage ne sont pas mesurés. Les stocks certifiés ICE, absents de la V2, ont été ajoutés ensuite dans le laboratoire Cacao Fundamentals.
- **Prévision, pas causalité.** L’absence de pouvoir prédictif ne prouve pas l’absence d’effet.
- **Ce n’est pas un conseil d’investissement.**

## Reproduire

Les règles complètes sont aux points 19 et 20 de [`protocole.md`](DEPOT/blob/main/protocole.md). Le code est dans [`src/cacao/lasso.py`](DEPOT/blob/main/src/cacao/lasso.py) et [`scripts/54_lasso_ols.py`](DEPOT/blob/main/scripts/54_lasso_ols.py), avec des tests automatiques, dont un qui vérifie qu’aucune variable n’utilise le futur. Les résultats sont dans `outputs/metriques/lasso_*.csv`, et la graine aléatoire est fixée à 42. Les analyses précédentes restent dans l’[historique du dépôt](DEPOT/tree/612c430).

Projet individuel du cours de machine learning en finance (emlyon). Le code, les calculs et la rédaction ont été réalisés avec l’aide de Claude Code (Anthropic).
""".replace("DEPOT", DEPOT), """At 5 sessions, an effect explaining 5% of the variance is almost always found. At 60 sessions, it is missed about four times out of five. The absence of results therefore rules out a clear single-variable effect in the short term, but **not a weak effect at long horizons**.

## Specification

| Step | Choice |
|---|---|
| Main target | Log return over 1, 5, 20, 60 and 120 sessions (LASSO then OLS) |
| Complementary targets | Direction at the same horizons (Logistic LASSO); log volatility over 5, 20, 60 and 120 sessions (LASSO then OLS) |
| Preprocessing | Learned on training data only: bounds at the 0.5 and 99.5 percentiles, median for missing values, standardisation, correlation filter at 0.95 |
| Choice of λ | 60 values; 5 internal chronological splits; minimum error |
| Validation | One test year at a time, expanding window; development 2010–2021, final period 2022–2026 |
| Gap | h sessions between training and test, so that no training target runs into the test period |
| Benchmarks | Returns: random walk, historical mean. Direction: historical frequency. Volatility: mean, past volatility, HAR |
| Success | Beat all benchmarks over the final period, Holm p below 5% across 14 models, and a positive gain in development |
| Uncertainty | Block bootstrap (2,000 draws), Newey-West errors, Benjamini-Hochberg |
| Noise threshold | 50 circular shifts of the target |

## Limits

- **The final period is not fully untouched.** An earlier version of the project, based on decision trees, had already been evaluated on 2010–2026. The LASSO rules were written after those results, but before any LASSO computation.
- **Few long windows.** At 120 sessions, 2022–2026 only contains 9 independent periods.
- **Linear models.** A threshold effect, such as an extreme drought, may escape them.
- **Factors missing from the V2 study.** Swollen shoot disease, prices guaranteed to farmers and illegal gold mining are not measured. ICE certified stocks, absent from V2, were added later in the Cacao Fundamentals lab.
- **Forecasting, not causality.** No predictive power does not prove no effect.
- **This is not investment advice.**

## Reproduce

The full rules are in points 19 and 20 of [`protocole.md`](DEPOT/blob/main/protocole.md) (in French). The code is in [`src/cacao/lasso.py`](DEPOT/blob/main/src/cacao/lasso.py) and [`scripts/54_lasso_ols.py`](DEPOT/blob/main/scripts/54_lasso_ols.py), with automated tests, including one that checks that no variable uses the future. Results are in `outputs/metriques/lasso_*.csv`, and the random seed is fixed at 42. Earlier analyses remain in the [repository history](DEPOT/tree/612c430).

Individual project for the machine learning in finance course (emlyon). The code, computations and writing were done with the help of Claude Code (Anthropic).
""".replace("DEPOT", DEPOT))])
