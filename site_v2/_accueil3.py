"""Page d'accueil : introduction au projet en trois niveaux de lecture, separee du tableau de bord du marche.

Importe a la fin de _lib3.py (W.acc_* dans index.qmd). Les chiffres viennent des fichiers de resultats :
V.faits() (etude V2 : 90 combinaisons, HAR a 20 seances, dernier prix de l'etude), L.faits() (287 variables),
D() (inventaire des 499 tests, P7), lab() (laboratoires). Les periodes et les series de prix reprennent
protocole.md (points 15, 16, 19, 22) et les rapports des laboratoires (cacao-lab, cacao-fundamentals,
cacao-advanced-forecasting, cacao-risk-engine), signales en commentaire.
"""
import _lib as L
import _lib2 as V
from _labo3 import n_tests, terme
from _lib3 import D, H, P, T, bandeau, date_longue, nf, pc, pv, resume_p7, source, tableau


def _G():
    return V.faits()


def pic_2024():
    """Fourchette 2010 - mi-2023, premier passage au-dessus de 10 000 $/t et plus haut de cloture (CC=F, serie de l'etude V2)."""
    p = V.prix()
    x = p["2010":"2023-06"]
    return x.min(), x.max(), p[p > 10000].index.min(), p.max(), p.idxmax()


# --------------------------------------------------------------------------- 30 secondes
def acc_reponse():
    C = D()["chiffres"]
    return H('<div class="reponse"><p>' + T(
        f"Ce projet étudie le prix du cacao à New York de 2005 à 2026, crise de 2024 comprise. Il cherche à <b>comprendre</b> ce qui fait bouger ce prix, à <b>tester</b> s’il est prévisible et à <b>anticiper</b> ses risques. Sur {C['tests']} tests jugés par des règles fixées à l’avance, aucun n’a permis de prévoir la direction du prix ; l’ampleur de ses mouvements, elle, se prévoit en partie.",
        f"This project studies the New York cocoa price from 2005 to 2026, including the 2024 crisis. It seeks to <b>understand</b> what moves this price, to <b>test</b> whether it is predictable and to <b>anticipate</b> its risks. Of {C['tests']} tests judged by rules set in advance, none made it possible to forecast the direction of the price; the size of its moves, however, is partly predictable.") + "</p></div>")


def acc_niveaux():
    a = [("#essentiel", T("30 secondes", "30 seconds"), T("Le sujet, les trois ambitions et le parcours conseillé", "The subject, the three ambitions and the suggested path")),
         ("#trois-minutes", T("3 minutes", "3 minutes"), T("Le contexte, la démarche et les principaux résultats", "Context, approach and main results")),
         ("#profondeur", T("En profondeur", "In depth"), T("Repères, limites, première étude et plan du site", "Reference points, limits, first study and site map"))]
    return H('<nav class="v3-acces v3-niveaux" aria-label="' + T("Niveaux de lecture", "Reading levels") + '">'
             + "".join(f'<a href="{h}"><b>{t}</b><span>{s}</span></a>' for h, t, s in a) + "</nav>")


def acc_ambitions():
    G, F = _G(), L.faits()
    cartes = [
        (T("Comprendre le prix", "Understanding the price"), T("Qu’est-ce qui accompagne ses mouvements ?", "What goes along with its moves?"),
         T(f"Le LASSO trie {F['n_cand']} variables (marchés, change, météo, géopolitique, fondamentaux) ; les épisodes et les régimes de marché sont datés. Le prix a connu un régime de volatilité inédit du {G['debut']} au {G['fin']}.",
           f"The LASSO sorts {F['n_cand']} variables (markets, FX, weather, geopolitics, fundamentals); episodes and market regimes are dated. The price went through an unprecedented volatility regime from {G['debut']} to {G['fin']}."),
         "regression.qmd", T("Régression et régimes", "Regression and regimes")),
        (T("Tester sa prévisibilité", "Testing its predictability"), T("Peut-on annoncer le prix avec l’information de l’époque ?", "Can the price be announced with the information of the time?"),
         T("Pour la direction, non : aucun modèle ne bat durablement « le prix ne bouge pas », de 1 séance à 12 mois. Pour la volatilité, en partie : elle dépend surtout de son propre passé.",
           "For direction, no: no model durably beats “the price does not move”, from 1 session to 12 months. For volatility, partly: it depends mainly on its own past."),
         "laboratoire.qmd#cartographie", T("Cartographie", "Map")),
        (T("Anticiper les risques", "Anticipating risk"), T("De combien le prix risque-t-il de bouger ?", "How much is the price likely to move?"),
         T("Des intervalles de prix et une probabilité de forte volatilité à 20 séances, recalculés chaque soir et enregistrés avant de connaître le résultat.",
           "Price intervals and a probability of high volatility at 20 sessions, recomputed every evening and recorded before the outcome is known."),
         "previsions.qmd", T("Prévisions & Risques", "Forecasts & Risk")),
    ]
    return H('<div class="v3-trois">' + "".join(f'<div><p class="q">{t}</p><p class="sq">{q}</p><p>{r}</p><p class="lien"><a href="{h}">{lien} →</a></p></div>' for t, q, r, h, lien in cartes) + "</div>")


def acc_parcours():
    e = [("laboratoire.qmd#essentiel", T("Le laboratoire en une minute", "The lab in one minute"), T("problématique, méthodes, résultats, limites", "question, methods, results, limits")),
         ("laboratoire.qmd#chronologie", T("La chronologie des recherches", "The research timeline"), T("pourquoi chaque étape a suivi la précédente", "why each step followed the previous one")),
         ("regression.qmd", T("La régression LASSO", "The LASSO regression"), T("expliquer le passé n’est pas prévoir", "explaining the past is not forecasting")),
         ("previsions.qmd", T("Prévisions & Risques", "Forecasts & Risk"), T("le résultat appliqué : intervalles, P7, calculateur", "the result in use: intervals, P7, calculator")),
         ("suivi.qmd", T("Suivi prospectif", "Live tracking"), T("le test que la recherche ne peut pas influencer", "the test the research cannot influence")),
         ("methode.qmd", T("Méthode", "Method"), T("validation, absence de fuite, reproductibilité", "validation, no leakage, reproducibility"))]
    return H(f'<p class="titre-fig">{T("Parcours conseillé pour découvrir le projet", "Suggested path to discover the project")}</p><ol class="v3-parcours">'
             + "".join(f'<li><a href="{h}">{t}</a><span>{s}</span></li>' for h, t, s in e) + "</ol>")


# --------------------------------------------------------------------------- tableau de bord (donnees actuelles)
def acc_marche_note():
    return H(bandeau(T("<b>Données actuelles.</b> Ces chiffres sont mis à jour chaque soir à partir du dernier cours. Ils décrivent l’état du marché et l’ampleur probable des mouvements, pas leur direction. Les résultats de recherche, plus bas, portent sur le passé (2005-2026) et ne changent pas d’un jour à l’autre.",
                       "<b>Current data.</b> These figures are updated every evening from the latest price. They describe the state of the market and the likely size of moves, not their direction. The research results further down concern the past (2005-2026) and do not change from day to day."), classe=""))


# --------------------------------------------------------------------------- 3 minutes
def acc_contexte():
    a, b, d1, mx, dmx = pic_2024()
    return H(
        "<p>" + T(f"Le cacao est produit surtout en Afrique de l’Ouest, en particulier en Côte d’Ivoire et au Ghana, et s’échange sur deux marchés à terme, à New York et à Londres. De 2010 à la mi-2023, le contrat de New York a clôturé entre {nf(a)} et {nf(b)} $ la tonne ; il a franchi 10 000 $ le {V.jour(d1)}, puis a clôturé jusqu’à {nf(mx)} $ le {V.jour(dmx)}. Mauvaises récoltes, maladies, météo, politiques des pays producteurs, positions des fonds : les explications avancées sont nombreuses.",
                  f"Cocoa is produced mainly in West Africa, especially Côte d’Ivoire and Ghana, and trades on two futures markets, New York and London. From 2010 to mid-2023, the New York contract closed between ${nf(a)} and ${nf(b)} a tonne; it passed $10,000 on {V.jour(d1)}, then closed as high as ${nf(mx)} on {V.jour(dmx)}. Poor harvests, diseases, weather, producer-country policies, fund positions: many explanations have been put forward.") + "</p>",
        "<p>" + T("<b>Problématique.</b> Ces facteurs permettent-ils de comprendre les variations du prix, et surtout de les <i>prévoir</i> avec l’information disponible au moment de la prévision ? Sinon, que peut-on prévoir de façon fiable ?",
                  "<b>Research question.</b> Do these factors help to understand price variations, and above all to <i>forecast</i> them with the information available at the time of the forecast? If not, what can be forecast reliably?") + "</p>",
        "<p>" + T("<b>Motivation.</b> Producteurs, négociants et chocolatiers subissent ces mouvements sans pouvoir les couvrir entièrement ; beaucoup de discours annoncent la suite du marché sans la tester. <b>Objectifs</b> : identifier les variables liées au prix, mesurer honnêtement ce qui se prévoit hors échantillon face à des références simples, et transformer ce qui se prévoit en outils de gestion du risque.",
                  "<b>Motivation.</b> Producers, traders and chocolate makers bear these moves without being able to hedge them fully; many commentaries announce where the market is heading without testing it. <b>Objectives</b>: identify the variables related to the price, measure honestly what can be forecast out of sample against simple benchmarks, and turn what can be forecast into risk-management tools.") + "</p>")


def acc_programmes():
    pr = [("Projet principal", T("Novembre-décembre 2026", "November-December 2026"), T("Quels facteurs expliquent et prévoient le prix ? Apprentissage automatique (V1), puis LASSO et économétrie (V2).", "Which factors explain and forecast the price? Machine learning (V1), then LASSO and econometrics (V2)."),
           T("rien sur la direction ; la volatilité dépend de son passé", "nothing on direction; volatility depends on its past"), "prog-projet-principal"),
          ("Cacao Lab", T("17-19 décembre", "17-19 December"), T("Un modèle plus flexible (18 modèles, des arbres aux réseaux de neurones) fait-il mieux ?", "Does a more flexible model (18 models, from trees to neural networks) do better?"),
           T("non pour le rendement ; volatilité à 1 et 5 séances", "no for returns; volatility at 1 and 5 sessions"), "prog-cacao-lab"),
          ("Cacao Fundamentals", T("19 décembre", "19 December"), T("L’offre et la demande publiées prévoient-elles le prix à 1-6 mois ?", "Do published supply and demand forecast the price at 1-6 months?"),
           T("non", "no"), "prog-cacao-fundamentals"),
          ("Advanced Forecasting", T("19 décembre", "19 December"), T("Satellites, climat, options : un signal plus précoce que les statistiques officielles ?", "Satellites, climate, options: a signal earlier than official statistics?"),
           T("non pour la direction ; distributions de prix", "no for direction; price distributions"), "prog-advanced-forecasting"),
          ("Risk Engine", T("20 décembre", "20 December"), T("Des probabilités fiables sur l’ampleur des mouvements ?", "Reliable probabilities on the size of moves?"),
           T("oui pour la forte volatilité à 20 séances (P7)", "yes for high volatility at 20 sessions (P7)"), "prog-risk-engine")]
    li = []
    for nom, d, q, r, ident in pr:
        n, k = n_tests(nom)
        li.append(f'<li><p class="date">{d}</p><p class="titre"><a href="laboratoire.qmd#{ident}">{nom}</a> <span class="compte">{n} tests · {k} {T("retenu" + ("s" if k > 1 else ""), "retained")}</span></p><p>{q}</p><p class="suite"><b>{T("Réponse", "Answer")} :</b> {r}</p></li>')
    li.append(f'<li><p class="date">{T("Depuis le 20 décembre", "Since 20 December")}</p><p class="titre"><a href="suivi.qmd">{T("Suivi prospectif", "Live tracking")}</a></p><p>{T("Les prévisions tiennent-elles sur des données que personne n’a encore vues ?", "Do the forecasts hold on data nobody has seen yet?")}</p><p class="suite"><b>{T("Réponse", "Answer")} :</b> {T("en cours, enregistrement quotidien", "under way, recorded daily")}</p></li>')
    return H("<p>" + T("Chaque programme part de la limite du précédent : quand un modèle échoue, on change de modèle ; quand les modèles échouent, on change de données ; quand seule la dispersion des prix se prévoit, on la transforme en probabilités et on la confronte à des benchmarks plus exigeants.",
                       "Each programme starts from the previous one’s limit: when a model fails, change the model; when the models fail, change the data; when only price dispersion can be forecast, turn it into probabilities and confront it with tougher benchmarks.") + "</p>",
             '<ol class="v3-chrono compact">' + "".join(li) + "</ol>",
             source(T("Détail de chaque étape (question, raison, résultat, ce qui en découle) : ", "Details of each step (question, reason, result, what followed): ") + f'<a href="laboratoire.qmd#chronologie">{T("chronologie des recherches", "research timeline")}</a>.'))


def acc_chiffres():
    C, G, F, p7 = D()["chiffres"], _G(), L.faits(), D()["p7"]
    R = resume_p7()
    lignes = [
        [f"<b>{C['tests']}</b>", T("tests de décision", "decision tests"),
         T("comparaisons d’un modèle à un benchmark, jugées par une règle écrite avant le calcul, dans les cinq programmes ; ils ne sont pas indépendants (mêmes années de prix, variantes proches)", "comparisons of a model with a benchmark, judged by a rule written before computation, across the five programmes; they are not independent (same price years, close variants)")],
        [f"<b>{C['retenus']}</b>", T("résultats retenus", "retained results"), T("tests qui remplissent leur règle après correction pour tests multiples ; tous portent sur la volatilité ou la dispersion du prix, aucun sur sa direction", "tests meeting their rule after multiple-testing correction; all concern volatility or price dispersion, none its direction")],
        [f"<b>0 / {G['n_modeles']}</b>", T("combinaisons de l’étude V2", "combinations in the V2 study"),
         T(f"modèle × cible × horizon de l’étude principale (LASSO, puis phases 2, 3, 5 et 6), jugés une seule fois sur 2022-2026 : aucune ne remplit toutes les conditions de réussite. Ces {G['n_modeles']} combinaisons font partie des {C['tests']} tests", f"model × target × horizon in the main study (LASSO, then phases 2, 3, 5 and 6), judged once over 2022-2026: none meets every success condition. These {G['n_modeles']} combinations are part of the {C['tests']} tests")],
        [f"<b>{F['n_cand']}</b>", T("variables candidates", "candidate variables"), T("variables économiques, financières, climatiques, géopolitiques et agricoles triées par le LASSO, chacune utilisée seulement après sa date de publication", "economic, financial, climatic, geopolitical and agricultural variables sorted by the LASSO, each used only after its publication date")],
        [f"<b>{pc(G['har20'], 0)}</b>", T("volatilité expliquée par le HAR", "volatility explained by the HAR"),
         T("part des variations du logarithme de la volatilité des 20 séances suivantes expliquée hors échantillon sur 2022-2026, par rapport à la moyenne historique (R²) ; un modèle simple, que les modèles plus complexes ne battent pas de façon prouvée à cet horizon", "share of the variation in the log of volatility over the next 20 sessions explained out of sample over 2022-2026, relative to the historical mean (R²); a simple model that more complex models do not provably beat at this horizon")],
        [f"<b>{pc(R['gain_f3'], 0)}</b>", T("gain de P7", "P7 gain"),
         T(f"baisse du {terme('brier', page='laboratoire.qmd')} de la probabilité de forte volatilité à 20 séances face à la fréquence des 3 années passées (série négociable, 2012-2026, p corrigée {pv(p7['p_holm'])}) ; ce n’est pas un taux de réussite", f"reduction in the {terme('brier', page='laboratoire.qmd')} of the probability of high volatility at 20 sessions against the frequency of the past 3 years (tradable series, 2012-2026, corrected p {pv(p7['p_holm'])}); it is not a success rate")],
    ]
    return H(tableau([T("Chiffre", "Figure"), T("Ce qu’il compte", "What it counts"), T("Définition exacte", "Exact definition")], lignes, classe="v3-def"))


def acc_resultats():
    pos = [T("La <b>volatilité</b> se prévoit en partie, surtout à partir de son propre passé : elle persiste et se regroupe dans le temps.", "<b>Volatility</b> is partly predictable, mainly from its own past: it persists and clusters over time."),
           T("À 1 et 5 séances, plusieurs modèles battent le HAR de référence (Cacao Lab), surtout grâce aux plus hauts et plus bas de la séance.", "At 1 and 5 sessions, several models beat the reference HAR (Cacao Lab), mainly thanks to the session’s highs and lows."),
           T("Les <b>distributions de prix</b> sont bien calibrées à court terme ; mais le modèle HAR ne fait pas mieux qu’un GARCH ou une EWMA.", "<b>Price distributions</b> are well calibrated in the short term; but the HAR model does no better than a GARCH or an EWMA."),
           T("La <b>probabilité de forte volatilité</b> à 20 séances (P7) bat la fréquence passée et la persistance, sur toutes les sous-périodes.", "The <b>probability of high volatility</b> at 20 sessions (P7) beats past frequency and persistence, in every sub-period.")]
    neg = [T("La <b>direction</b> et le <b>rendement</b> du prix ne sont prévus par aucun modèle, de 1 séance à 12 mois, avec aucune famille de données.", "The <b>direction</b> and <b>return</b> of the price are forecast by no model, from 1 session to 12 months, with no data family."),
           T("Les <b>fondamentaux</b> publiés (ICCO, stocks ICE, FAOSTAT) et le <b>climat</b> vu par satellite ne battent pas les références naïves.", "Published <b>fundamentals</b> (ICCO, ICE stocks, FAOSTAT) and <b>climate</b> seen by satellite do not beat naive benchmarks."),
           T("Les 116 <b>stratégies de tendance</b> testées avec coûts ne sont pas retenues.", "The 116 <b>trend strategies</b> tested with costs are not retained."),
           T("Le prix semble <b>devancer les révisions de l’ICCO</b>, mais ce lien ne passe plus la correction pour tests multiples (p corrigée 0,055) et ne prévoit rien hors échantillon.", "The price seems to <b>lead ICCO revisions</b>, but this link no longer survives the multiple-testing correction (corrected p 0.055) and forecasts nothing out of sample.")]
    col = lambda t, l, c: f'<div class="{c}"><p class="q">{t}</p><ul>' + "".join(f"<li>{x}</li>" for x in l) + "</ul></div>"
    return H('<div class="v3-deux">' + col(T("Ce qui se prévoit", "What can be forecast"), pos, "pos") + col(T("Ce qui ne se prévoit pas", "What cannot be forecast"), neg, "neg") + "</div>",
             source(T("Résultats retenus et nuancés : ", "Retained and qualified results: ") + f'<a href="laboratoire.qmd#retenus">{T("tableau des résultats retenus", "table of retained results")}</a> · '
                    + f'<a href="laboratoire.qmd#conclusions">{T("pourquoi les résultats négatifs comptent", "why negative results matter")}</a>'))


def acc_direction():
    return H("<p>" + T("Plusieurs raisons, compatibles avec les résultats mais pas toutes démontrées, expliquent l’échec des prévisions de direction :", "Several reasons, consistent with the results but not all demonstrated, explain why direction forecasts failed:") + "</p><ul>"
             + "<li>" + T("<b>Le prix intègre vite l’information publique.</b> Une statistique officielle arrive tard et est connue de tous : le marché a souvent déjà bougé (le prix varie avant les révisions de l’ICCO).", "<b>The price absorbs public information quickly.</b> An official statistic arrives late and is known to everyone: the market has often already moved (the price varies before ICCO revisions).") + "</li>"
             + "<li>" + T("<b>Les relations changent.</b> Un effet visible en 2010-2021 disparaît ou s’inverse en 2022-2026, crise de 2024 comprise.", "<b>Relations change.</b> An effect visible in 2010-2021 vanishes or reverses in 2022-2026, including the 2024 crisis.") + "</li>"
             + "<li>" + T("<b>Le bruit domine.</b> Les variations de court terme sont grandes par rapport à un éventuel signal ; aux longs horizons, il y a trop peu de périodes indépendantes pour détecter un effet modeste.", "<b>Noise dominates.</b> Short-term variations are large relative to any signal; at long horizons there are too few independent periods to detect a modest effect.") + "</li></ul>"
             + "<p>" + T("La volatilité, elle, <b>persiste</b> : une période agitée est souvent suivie d’une autre. C’est un phénomène mesurable et stable, et c’est l’information dont a besoin celui qui gère un risque (marges, couvertures, achats). La recherche s’est donc orientée vers des <b>prévisions probabilistes</b> : non plus « le prix va-t-il monter ? », mais « dans quel intervalle sera-t-il probablement, et quelle est la probabilité d’une forte agitation ? ».",
                         "Volatility, however, <b>persists</b>: a turbulent period is often followed by another. It is a measurable and stable phenomenon, and it is the information needed by anyone managing a risk (margins, hedges, purchases). The research therefore turned to <b>probabilistic forecasts</b>: no longer “will the price rise?”, but “in what range is it likely to be, and what is the probability of strong turbulence?”.") + "</p>")


def acc_applications():
    a = [("previsions.qmd#eventail", "Risk Engine", T("Éventail des prix et intervalles à 1, 5 et 20 séances, sans direction supposée.", "Price fan and intervals at 1, 5 and 20 sessions, with no assumed direction.")),
         ("previsions.qmd#calculateur", T("Calculateur de probabilités", "Probability calculator"), T("Probabilité que le prix soit au-dessus ou au-dessous d’un seuil à l’horizon, ou qu’il le touche en cours de route.", "Probability that the price is above or below a threshold at the horizon, or touches it along the way.")),
         ("previsions.qmd#volatilite", T("Indicateur de forte volatilité", "High-volatility indicator"), T("P7 : probabilité d’un épisode agité dans les 20 prochaines séances, le résultat le plus solide.", "P7: probability of a turbulent episode in the next 20 sessions, the most robust result.")),
         ("suivi.qmd", T("Suivi prospectif", "Live tracking"), T("Chaque prévision est enregistrée avant le résultat, jamais modifiée, puis évaluée.", "Each forecast is recorded before the outcome, never altered, then evaluated."))]
    return H('<div class="v3-acces">' + "".join(f'<a href="{h}"><b>{t}</b><span>{s}</span></a>' for h, t, s in a) + "</div>",
             source(T("Résultats de modèles, pas un conseil d’investissement.", "Model results, not investment advice.")))


# --------------------------------------------------------------------------- en profondeur
def acc_reperes():
    G, C = _G(), D()["chiffres"]
    lignes = [
        [T("Deux décomptes", "Two counts"), T(f"<b>{G['n_modeles']} combinaisons</b> : la grille de décision de l’étude V2 (LASSO et phases 2, 3, 5 et 6), jugée sur 2022-2026. <b>{C['tests']} tests</b> : tous les tests de décision des cinq programmes, dont ces {G['n_modeles']} combinaisons, la première version, les stratégies et les quatre laboratoires.",
                                                  f"<b>{G['n_modeles']} combinations</b>: the decision grid of the V2 study (LASSO and phases 2, 3, 5 and 6), judged over 2022-2026. <b>{C['tests']} tests</b>: all decision tests of the five programmes, including these {G['n_modeles']} combinations, the first version, the strategies and the four labs.")],
        # Series de prix : protocole.md points 15.2 et 16 ; rapports cacao-lab, cacao-risk-engine.
        [T("Prix de référence", "Reference prices"), T("<b>CC=F</b> (Yahoo Finance, public) : contrat de New York le plus proche, qui saute aux changements d’échéance ; utilisé par l’étude V2, le tableau de bord, les prévisions du jour, Cacao Lab et le laboratoire avancé. <b>Série négociable</b> (Bloomberg, sous licence) : contrats enchaînés selon une règle fixée à l’avance, sans ces sauts ; utilisée pour les stratégies et les résultats principaux du Risk Engine (répliqués sur CC=F), et comme contrôle des autres laboratoires. <b>Londres</b> (Bloomberg) : pour les comparaisons Londres-New York. Des données sous licence, seuls des résultats agrégés sont publiés.",
                                                         "<b>CC=F</b> (Yahoo Finance, public): the nearest New York contract, which jumps at contract rolls; used by the V2 study, the dashboard, today’s forecasts, Cacao Lab and the advanced lab. <b>Tradable series</b> (Bloomberg, licensed): contracts chained by a rule set in advance, without those jumps; used for the strategies and the main results of the Risk Engine (replicated on CC=F), and as a check for the other labs. <b>London</b> (Bloomberg): for London-New York comparisons. From licensed data, only aggregated results are published.")],
        [T("Deux « derniers prix »", "Two “latest prices”"), T(f"<b>{nf(G['dernier'])} $/t</b> est la clôture du {G['date']}, fin de l’étude V2 : les résultats historiques s’arrêtent là. Le tableau de bord affiche le dernier cours connu, mis à jour chaque soir.",
                                                              f"<b>${nf(G['dernier'])}/t</b> is the close of {G['date']}, end of the V2 study: historical results stop there. The dashboard shows the latest known price, updated every evening.")],
        # Periodes : protocole.md point 19 ; rapports des laboratoires.
        [T("Périodes de validation", "Validation periods"), T("<b>Étude V2</b> : développement 2010-2021, examen final 2022 au 3 novembre 2026, lu une seule fois. <b>Première version et Cacao Lab</b> : validation année par année 2010-2026. <b>Fundamentals, Advanced (distributions) et Risk Engine</b> : 2012-2026. Chaque laboratoire contrôle aussi 2010/2012-2021 et 2022-2026 séparément. <b>Suivi prospectif</b> : depuis le 20 décembre 2026.",
                                                                "<b>V2 study</b>: development 2010-2021, final exam 2022 to 3 November 2026, read only once. <b>First version and Cacao Lab</b>: year-by-year validation 2010-2026. <b>Fundamentals, Advanced (distributions) and Risk Engine</b>: 2012-2026. Each lab also checks 2010/2012-2021 and 2022-2026 separately. <b>Live tracking</b>: since 20 December 2026.")],
        [T("V2 et V3", "V2 and V3"), T("Les pages d’analyse quantitative présentent l’étude V2, figée au 3 novembre 2026. Les laboratoires (V3) l’ont ensuite réexaminée : ils confirment l’absence de prévision de direction, précisent la prévisibilité de la volatilité, et retirent le seul signal de la V2, le lien avec les révisions de l’ICCO (p corrigée 0,019 sur 2 tests, puis 0,055 sur 14). En cas de désaccord, la conclusion la plus récente prime.",
                                       "The quantitative analysis pages present the V2 study, frozen at 3 November 2026. The labs (V3) then re-examined it: they confirm that direction cannot be forecast, refine the predictability of volatility, and withdraw the V2’s only signal, the link with ICCO revisions (corrected p 0.019 over 2 tests, then 0.055 over 14). Where they disagree, the most recent conclusion prevails.")],
    ]
    return H(tableau([T("Repère", "Point"), T("Ce qu’il faut savoir", "What to know")], lignes, classe="v3-def"))


def acc_limites():
    l = [T("Les tests réutilisent la même histoire des prix : ils ne sont pas indépendants, et aucune période historique n’est restée vierge.", "The tests reuse the same price history: they are not independent, and no historical period remained untouched."),
         T("Corrélation n’est pas causalité : aucun résultat du site ne prouve qu’un facteur cause le prix.", "Correlation is not causation: no result on the site proves that a factor causes the price."),
         T("Un résultat négatif n’est pas une preuve d’imprévisibilité : d’autres données (arrivées aux ports, primes physiques, consensus d’analystes) pourraient changer la conclusion.", "A negative result is not proof of unpredictability: other data (port arrivals, physical premiums, analyst consensus) could change the conclusion."),
         T("Les résultats ne valent que pour les horizons évalués (1 séance à 12 mois) et ne sont pas des conseils d’investissement.", "The results hold only for the horizons evaluated (1 session to 12 months) and are not investment advice.")]
    return H("<ul>" + "".join(f"<li>{x}</li>" for x in l) + "</ul>",
             source(f'<a href="laboratoire.qmd#limites">{T("Limites détaillées", "Detailed limits")}</a> · <a href="laboratoire.qmd#amendements">{T("amendements aux protocoles", "protocol amendments")}</a> · <a href="methode.qmd#limites">{T("limites de la méthode", "method limits")}</a>'))


def acc_constats():
    """Les reponses en bref, mises en coherence avec les laboratoires (V3)."""
    G = _G()
    lien = lambda u, f, e: f'<a style="white-space:nowrap" href="{u}">{T(f, e)}</a>'
    oui, non, part = T("<b>Oui</b>", "<b>Yes</b>"), T("<b>Non</b>", "<b>No</b>"), T("<b>En partie</b>", "<b>Partly</b>")
    x = [
        [T("Peut-on prévoir le prix ?", "Can the price be forecast?"), non, T("Aucun modèle ne bat de façon démontrée « le prix ne bouge pas » : de 5 séances à 12 mois dans l’étude V2, de 1 séance à 12 mois avec les laboratoires", "No model is proven to beat “the price does not move”: from 5 sessions to 12 months in the V2 study, from 1 session to 12 months with the labs"), lien("evaluation.qmd", "Évaluation", "Evaluation")],
        [T("Peut-on prévoir sa volatilité ?", "Can its volatility be forecast?"), part, T(f"À 20 séances, un modèle simple, le HAR, en explique {pc(G['har20'], 0)} hors échantillon, et aucun modèle plus complexe ne fait mieux de façon prouvée. À 1 et 5 séances, plusieurs modèles battent le HAR de référence (Cacao Lab)", f"At 20 sessions, a simple model, the HAR, explains {pc(G['har20'], 0)} of it out of sample, and no more complex model is proven better. At 1 and 5 sessions, several models beat the reference HAR (Cacao Lab)"), lien("prevision.qmd", "Prévision", "Forecasting")],
        [T("Peut-on anticiper une forte volatilité ?", "Can high volatility be anticipated?"), oui, T("À 20 séances, mieux que la fréquence passée et que la persistance (P7)", "At 20 sessions, better than past frequency and persistence (P7)"), lien("previsions.qmd#volatilite", "Prévisions & Risques", "Forecasts & Risk")],
        [T("Le marché a-t-il changé de régime ?", "Has the market changed regime?"), oui, T(f"La volatilité a atteint un niveau inédit du {G['debut']} au {G['fin']}", f"Volatility reached an unprecedented level from {G['debut']} to {G['fin']}"), lien("regimes.qmd", "Régimes", "Regimes")],
        [T("Une variable annonce-t-elle le prix de façon stable ?", "Does any variable consistently signal the price?"), non, T("Aucune des 287 variables du LASSO, ni les fondamentaux, le climat, les satellites ou les options testés ensuite", "None of the LASSO’s 287 variables, nor the fundamentals, climate, satellites or options tested afterwards"), lien("selection.qmd", "Sélection LASSO", "LASSO selection")],
        [T("Le marché devance-t-il les statistiques officielles ?", "Is the market ahead of official statistics?"), T("<b>Indice</b>", "<b>Evidence</b>"), T("Le prix monte plutôt avant les révisions de l’ICCO vers le déficit ; lien non retenu au dernier réexamen (p corrigée 0,055)", "The price tends to rise before ICCO revisions towards a deficit; link not retained at the latest re-examination (corrected p 0.055)"), lien("fondamentaux.qmd", "Fondamentaux", "Fundamentals")],
    ]
    return H(tableau(["Question", T("Réponse", "Answer"), T("Résultat", "Result"), T("Détail", "Details")], x))


def acc_plan():
    g = [(T("Le marché", "The market"), [("marche.qmd", T("Marché", "Market")), ("fondamentaux.qmd", T("Analyse fondamentale", "Fundamental analysis")), ("anticipations.qmd", T("Anticipations du marché", "Market expectations")), ("donnees.qmd", T("Données", "Data"))]),
         (T("L’étude V2", "The V2 study"), [("historique.qmd", T("Épisodes et événements", "Episodes and events")), ("selection.qmd", T("Sélection LASSO", "LASSO selection")), ("regression.qmd", T("Régression", "Regression")), ("interpretation.qmd", T("Interprétation", "Interpretation")), ("regimes.qmd", T("Régimes", "Regimes")), ("prevision.qmd", T("Prévisions historiques", "Historical forecasts")), ("evaluation.qmd", T("Évaluation des modèles", "Model evaluation"))]),
         (T("Prévoir et vérifier", "Forecast and check"), [("previsions.qmd", T("Prévisions & Risques", "Forecasts & Risk")), ("suivi.qmd", T("Suivi prospectif", "Live tracking"))]),
         (T("Recherche et méthode", "Research and method"), [("laboratoire.qmd", T("Laboratoire de recherche", "Research Lab")), ("methode.qmd", T("Méthode", "Method"))])]
    return H('<div class="v3-plan">' + "".join(f'<div><p class="q">{t}</p><ul>' + "".join(f'<li><a href="{h}">{n}</a></li>' for h, n in l) + "</ul></div>" for t, l in g) + "</div>")
