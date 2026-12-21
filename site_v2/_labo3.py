"""Page Laboratoire de recherche : contenus pedagogiques (synthese, chronologie, cartographie, resultats retenus,
programmes en six questions, rigueur, glossaire, references).

Importe a la fin de _lib3.py (W.lab_* dans les pages). Les chiffres viennent des fichiers de resultats :
inventaire des tests (data/live/v3/inventaire_experiences.csv, via D()), decisions des laboratoires (data/labos/),
metriques du projet principal (outputs/metriques/). Les textes reprennent les rapports de chaque programme :
- Projet CACAO : protocole.md (points 14, 15, 21 a 26), pages du site V1 et V2 ;
- cacao-lab/reports/rapport_final.md (2026-12-19) ;
- cacao-fundamentals/reports/rapport_final.md (2026-12-19) ;
- cacao-advanced-forecasting/reports/rapport_final.md et amendements.md (2026-12-19) ;
- cacao-risk-engine/reports/rapport_resultats.md et amendements.md (2026-12-20).
Les chiffres repris de ces rapports sans fichier de resultats copie dans data/labos/ sont signales par un commentaire.
"""
from functools import lru_cache

import pandas as pd

import _lib as L
from _lib3 import D, H, P, T, bandeau, date_longue, e, lab, labo_raisons, nf, pc, pv, resume_p7, source, tableau, tuile
from cacao.v3.config import MIN_EVALUATIONS


# --------------------------------------------------------------------------- donnees
@lru_cache(None)
def inv():
    """Inventaire des tests de decision (hors sources non realisables), comme sur le reste de la page."""
    return pd.DataFrame([r for r in D()["inventaire"] if r["statut"] != "non realisable"])


def nuance(r) -> str:
    """Resultats retenus selon leur protocole, puis nuances par un controle ou un programme ulterieur.
    Sources : cacao-lab/reports/rapport_final.md (lecture, controle face au HAR sur Parkinson, ajoute apres coup) ;
    cacao-risk-engine/reports/rapport_resultats.md (mission 1 : egalite du moteur HAR avec GARCH et EWMA)."""
    if r["statut"] != "retenu":
        return ""
    if r["programme"] == "Advanced Forecasting" and str(r["etape"]).startswith("H8"):
        return "releve"
    if r["programme"] == "Cacao Lab" and r["cible"] == "volatilite" and hz(r["horizon"]) == "1":
        return "attribue"
    return ""


def hz(h) -> str:
    """Horizon en texte : 1, 5, 20, 60, 120 ou « 3 mois »..."""
    return str(h).split(".")[0] if str(h).replace(".", "").isdigit() else str(h)


def n_tests(programme, etape=None):
    x = inv()
    x = x[x.programme == programme]
    if etape:
        x = x[x.etape.str.startswith(etape)]
    return len(x), int((x.statut == "retenu").sum())


@lru_cache(None)
def v1():
    """Premiere version (novembre 2026) : gradient boosting et foret aleatoire sur les 9 cibles, lecture brute."""
    m = pd.read_csv(L.RACINE / "outputs" / "metriques" / "modele_horizons.csv").query("lecture == 'brute'")
    gb, rf = m[m.modele == "gradient_boosting"], m[m.modele == "random_forest"]
    return {"cibles": len(gb), "gb": int(gb.bat_benchmark.sum()), "rf": int(rf.bat_benchmark.sum())}


def terme(cle, mot=None, page=""):
    """Terme technique : definition au survol (title) et lien vers le glossaire (page Laboratoire)."""
    g = GLOSSAIRE[cle]
    return f'<a class="v3-terme" href="{page}#g-{cle}" title="{e(T(*g[1]))}">{mot or T(*g[0])}</a>'


# --------------------------------------------------------------------------- niveau 1
def lab_lecture():
    a = [("#essentiel", T("1 minute", "1 minute"), T("Le projet, sa démarche et ses conclusions", "The project, its approach and its conclusions")),
         ("#demarche", T("5 minutes", "5 minutes"), T("La chronologie des recherches et les principaux résultats", "The research timeline and the main results")),
         ("#approfondi", T("Lecture approfondie", "In depth"), T("Les cinq programmes, les méthodes, les limites et les 499 tests", "The five programmes, methods, limits and the 499 tests"))]
    return H('<nav class="v3-acces v3-niveaux" aria-label="' + T("Niveaux de lecture", "Reading levels") + '">'
             + "".join(f'<a href="{h}"><b>{t}</b><span>{s}</span></a>' for h, t, s in a) + "</nav>")


def lab_synthese():
    C = D()["chiffres"]
    F = L.faits()
    items = [
        (T("Problématique", "Research question"),
         T("En 2024, le contrat à terme de cacao de New York a dépassé 10 000 $ la tonne pour la première fois. Peut-on comprendre les variations de ce prix et les prévoir, avec des données disponibles au moment de la prévision ?",
           "In 2024, the New York cocoa futures contract exceeded $10,000 a tonne for the first time. Can the variations of this price be understood and forecast, with data available at the time of the forecast?")),
        (T("Objectifs", "Objectives"),
         T("<b>Économique</b> : savoir si le climat, la production, les stocks ou les marchés financiers annoncent les mouvements du prix, et dans quelle mesure on peut anticiper le risque. <b>Scientifique</b> : tester ces hypothèses avec des règles fixées avant le calcul, sur des données que le modèle n’a pas vues.",
           "<b>Economic</b>: find out whether climate, production, stocks or financial markets announce price moves, and how far risk can be anticipated. <b>Scientific</b>: test these hypotheses with rules set before computation, on data the model has not seen.")),
        (T("Données", "Data"),
         T(f"Cours de New York et de Londres (2005-2026), marchés liés et change, météo et satellites, fondamentaux (ICCO, ICE, FAOSTAT, broyages européens), options, géopolitique : {F['n_cand']} variables candidates dans l’analyse principale, chacune utilisée seulement après sa date de publication.",
           f"New York and London prices (2005-2026), related markets and FX, weather and satellites, fundamentals (ICCO, ICE, FAOSTAT, European grindings), options, geopolitics: {F['n_cand']} candidate variables in the main analysis, each used only after its publication date.")),
        (T("Méthodes", "Methods"),
         T(f"Économétrie ({terme('lasso')}, régression linéaire, modèles autorégressifs, {terme('garch')}, {terme('har')}, régimes), apprentissage automatique (gradient boosting, forêts aléatoires, XGBoost, réseaux de neurones…), modèles fondamentaux et prévisions probabilistes.",
           f"Econometrics ({terme('lasso')}, linear regression, autoregressive models, {terme('garch')}, {terme('har')}, regimes), machine learning (gradient boosting, random forests, XGBoost, neural networks…), fundamental models and probabilistic forecasts.")),
        (T("Validation", "Validation"),
         T(f"{terme('hors', 'Validation hors échantillon')} année par année, face à des {terme('benchmark', 'benchmarks')} simples comme la {terme('marche')} ; règle de décision écrite avant le calcul ; {terme('holm')} ; contrôles par sous-période et sur une seconde série ; recherche de {terme('fuite')} ; depuis le 20 décembre 2026, {terme('prospectif', 'suivi prospectif')}.",
           f"{terme('hors', 'Out-of-sample validation')} year by year, against simple {terme('benchmark', 'benchmarks')} such as the {terme('marche')}; decision rule written before computation; {terme('holm')}; checks by sub-period and on a second series; checks for {terme('fuite')}; since 20 December 2026, {terme('prospectif', 'live tracking')}.")),
        (T("Résultats", "Results"),
         T(f"{C['tests']} tests de décision, {C['retenus']} résultats retenus. <b>La direction du prix n’a pas pu être prévue</b>, ni par les variables économiques, ni par 18 modèles, ni par les fondamentaux ou les satellites. <b>L’ampleur des mouvements est en partie prévisible</b> : volatilité à court terme, distributions, et surtout la probabilité d’un épisode de forte volatilité dans les 20 séances suivantes (P7).",
           f"{C['tests']} decision tests, {C['retenus']} retained results. <b>The direction of the price could not be forecast</b>, neither by economic variables, nor by 18 models, nor by fundamentals or satellites. <b>The size of moves is partly predictable</b>: short-term volatility, distributions, and above all the probability of a high-volatility episode in the next 20 sessions (P7).")),
        (T("Limites et perspectives", "Limits and outlook"),
         T("Les tests réutilisent la même histoire des prix et ne sont pas indépendants ; certaines données utiles n’existent pas en accès public (arrivées aux ports, primes physiques) ; une partie des données est sous licence. Perspective : le suivi prospectif, qui jugera les prévisions sur des données que personne n’a encore vues, et de nouvelles sources si elles deviennent disponibles.",
           "The tests reuse the same price history and are not independent; some useful data do not exist publicly (port arrivals, physical premiums); part of the data is licensed. Outlook: live tracking, which will judge the forecasts on data nobody has seen yet, and new sources if they become available.")),
    ]
    return H('<dl class="v3-synthese">' + "".join(f"<div><dt>{t}</dt><dd>{x}</dd></div>" for t, x in items) + "</dl>")


def lab_trois_questions():
    F = L.faits()
    cartes = [
        (T("Expliquer le passé", "Explaining the past"), T("Quelles variables ont accompagné les variations passées du prix ?", "Which variables went along with past price variations?"),
         T(f"Facile, mais trompeur : à 120 séances, {F['k_in']} variables « expliquent » {L.pc(F['r2_in'])} des rendements passés, alors que le même procédé prévoit moins bien que la moyenne historique sur la période finale. Une relation passée n’est ni une cause, ni une prévision.",
           f"Easy, but misleading: at 120 sessions, {F['k_in']} variables “explain” {L.pc(F['r2_in'])} of past returns, while the same procedure forecasts worse than the historical mean over the final period. A past relation is neither a cause nor a forecast."),
         "regression.qmd", T("Régression", "Regression")),
        (T("Prévoir la direction", "Forecasting the direction"), T("Le prix montera-t-il ou baissera-t-il ?", "Will the price rise or fall?"),
         T("Non démontré : aucun des tests sur le rendement ou le sens du prix ne bat durablement la marche aléatoire, de 1 séance à 12 mois.",
           "Not demonstrated: none of the tests on the return or the direction of the price durably beats the random walk, from 1 session to 12 months."),
         "#cartographie", T("Cartographie", "Map")),
        (T("Anticiper les risques", "Anticipating risk"), T("De combien le prix risque-t-il de bouger ?", "How much is the price likely to move?"),
         T("En partie : la volatilité persiste et se regroupe dans le temps. Les intervalles de prix sont bien calibrés à court terme, et la probabilité d’une forte volatilité à 20 séances bat nettement les benchmarks (P7).",
           "In part: volatility persists and clusters over time. Price intervals are well calibrated in the short term, and the probability of high volatility at 20 sessions clearly beats the benchmarks (P7)."),
         "#p7", "P7"),
    ]
    return H('<div class="v3-trois">' + "".join(f'<div><p class="q">{t}</p><p class="sq">{q}</p><p>{r}</p><p class="lien"><a href="{h}">{lien} →</a></p></div>' for t, q, r, h, lien in cartes) + "</div>")


# --------------------------------------------------------------------------- niveau 2 : chronologie
def lab_chronologie():
    V = v1()
    n14, _ = n_tests("Projet principal", "Phase 2 (V1)")
    n15, _ = n_tests("Projet principal", "Point 15")
    nl, _ = n_tests("Projet principal", "LASSO")
    nv2 = {k: n_tests("Projet principal", f"V2 phase {k}")[0] for k in (2, 3, 4, 5, 6)}
    nlab, rlab = n_tests("Cacao Lab")
    nf_, rf_ = n_tests("Cacao Fundamentals")
    na, ra = n_tests("Advanced Forecasting")
    nr, rr = n_tests("Risk Engine")
    F = L.faits()
    gb_fr = (f"ne bat le meilleur modèle sans facteurs sur aucune des {V['cibles']} cibles" if V["gb"] == 0
             else f"bat le meilleur modèle sans facteurs sur {V['gb']} des {V['cibles']} cibles")
    gb_en = (f"beats the best model without factors on none of the {V['cibles']} targets" if V["gb"] == 0
             else f"beats the best model without factors on {V['gb']} of the {V['cibles']} targets")
    etapes = [
        (T("Novembre - début décembre 2026", "November - early December 2026"), T("Première version : huit familles de facteurs", "First version: eight factor families"),
         T("Quelle famille de facteurs (climat, géopolitique, biodiversité, coûts, production, marchés, investisseurs, demande) apporte le plus d’information pour prévoir le cacao ?",
           "Which factor family (climate, geopolitics, biodiversity, costs, production, markets, investors, demand) brings the most information to forecast cocoa?"),
         T("La crise de 2024 pose la question de ses moteurs : météo, maladies, politiques des pays producteurs, spéculation.",
           "The 2024 crisis raises the question of its drivers: weather, diseases, producer-country policies, speculation."),
         T(f"Protocole validé le 7 novembre, avant tout calcul. Gradient boosting (modèle principal) et forêt aléatoire (contrôle) : le gradient boosting {gb_fr}. Aucun classement des familles n’a donc été présenté. Puis {n14} tests de prévision (aucun ne bat la marche aléatoire) et {n15} stratégies de tendance avec coûts, règles fixées le 8 novembre et calculées en décembre (aucune retenue).",
           f"Protocol validated on 7 November, before any computation. Gradient boosting (main model) and random forest (control): gradient boosting {gb_en}. No family ranking was therefore presented. Then {n14} forecasting tests (none beats the random walk) and {n15} trend strategies with costs, rules set on 8 November and computed in December (none retained)."),
         T("Un modèle qui ne prévoit pas mieux qu’un benchmark ne permet pas de classer les familles. La version mêlait aussi explication et prévision : il fallait les séparer.",
           "A model that forecasts no better than a benchmark cannot rank the families. This version also mixed explanation and forecasting: they had to be separated.")),
        (T("17 décembre 2026", "17 December 2026"), T("Refonte économétrique : LASSO et régression linéaire", "Econometric redesign: LASSO and linear regression"),
         T("Quelles variables accompagnent les variations passées, et lesquelles aident vraiment à prévoir ?", "Which variables go along with past variations, and which really help to forecast?"),
         T("Une méthode plus lisible, qui sépare l’explication du passé (dans l’échantillon) de la prévision (hors échantillon).", "A more readable method that separates explaining the past (in sample) from forecasting (out of sample)."),
         T(f"LASSO sur {F['n_cand']} variables puis OLS ({nl} tests), suivis de cinq phases : autorégressifs et volatilité ({nv2[2]}), régimes ({nv2[3]}), événements ICCO ({nv2[4]}), fondamentaux à 3-12 mois et révisions ICCO ({nv2[5]}), hybrides ({nv2[6]}). Aucun modèle validé. Un seul signal : le prix devance les révisions de l’ICCO.",
           f"LASSO on {F['n_cand']} variables then OLS ({nl} tests), followed by five phases: autoregressive and volatility ({nv2[2]}), regimes ({nv2[3]}), ICCO events ({nv2[4]}), 3-12-month fundamentals and ICCO revisions ({nv2[5]}), hybrids ({nv2[6]}). No model validated. A single signal: the price leads ICCO revisions."),
         T("Les modèles linéaires échouent. L’échec vient-il de leur rigidité ?", "Linear models fail. Does the failure come from their rigidity?")),
        (T("17-19 décembre", "17-19 December"), T("Cacao Lab : compétition de 18 modèles", "Cacao Lab: an 18-model competition"),
         T("Un modèle plus flexible (arbres, réseaux de neurones, régimes) trouve-t-il ce que les modèles linéaires ratent ?", "Does a more flexible model (trees, neural networks, regimes) find what linear models miss?"),
         T("Si l’échec venait de modèles trop simples, des modèles non linéaires devraient faire mieux.", "If the failure came from overly simple models, non-linear models should do better."),
         T(f"{nlab} tests, validation année par année 2010-2026. Rendements : aucun modèle ne bat la marche aléatoire. Volatilité : {rlab} résultats retenus, à 1 et 5 séances.",
           f"{nlab} tests, year-by-year validation 2010-2026. Returns: no model beats the random walk. Volatility: {rlab} retained results, at 1 and 5 sessions."),
         T("La complexité n’aide pas sur la direction. L’information manque peut-être dans les données de marché : il faut regarder l’économie réelle.", "Complexity does not help with direction. Perhaps the information is missing from market data: look at the real economy.")),
        (T("19 décembre", "19 December"), T("Cacao Fundamentals : offre et demande", "Cacao Fundamentals: supply and demand"),
         T("Les déséquilibres entre offre et demande (stocks, broyages, surplus) prévoient-ils le prix à 1-6 mois ?", "Do supply-demand imbalances (stocks, grindings, surplus) forecast the price at 1-6 months?"),
         T("C’est l’explication économique classique du prix d’une matière première, qui agit plutôt à moyen terme.", "It is the classic economic explanation of a commodity price, acting rather over the medium term."),
         T(f"10 modèles, {nf_} tests à 20, 60 et 120 séances, données datées à leur publication : {rf_} retenu.",
           f"10 models, {nf_} tests at 20, 60 and 120 sessions, data dated at publication: {rf_} retained."),
         T("Les statistiques publiques arrivent tard et sont connues de tous. Des données plus précoces ou différentes feraient-elles mieux ?", "Public statistics arrive late and are known to everyone. Would earlier or different data do better?")),
        (T("19 décembre", "19 December"), T("Advanced Forecasting : satellites, climat et anticipations", "Advanced Forecasting: satellites, climate and expectations"),
         T("La pluie, les images satellites ou les options anticipent-elles la récolte et le prix avant les annonces officielles ?", "Do rainfall, satellite images or options anticipate the harvest and the price before official releases?"),
         T("Seul un signal plus précoce ou différent de l’information publique pourrait battre le marché.", "Only a signal earlier than, or different from, public information could beat the market."),
         T(f"{na} hypothèses fixées à l’avance. Les prévisions de récolte ne battent pas « production inchangée » ; rien sur la direction. {ra} retenus : la distribution des rendements conditionnée par la volatilité ({terme('har')}) bat la distribution historique à 1, 5 et 20 séances.",
           f"{na} hypotheses set in advance. Harvest forecasts do not beat “unchanged production”; nothing on direction. {ra} retained: the return distribution conditioned on volatility ({terme('har')}) beats the historical distribution at 1, 5 and 20 sessions."),
         T("Seule la dispersion des prix est prévisible : il faut la transformer en probabilités fiables et la confronter à des benchmarks plus exigeants.", "Only price dispersion is predictable: it must be turned into reliable probabilities and confronted with tougher benchmarks.")),
        (T("20 décembre", "20 December"), T("Risk Engine : prévisions probabilistes", "Risk Engine: probabilistic forecasts"),
         T("Peut-on produire des probabilités fiables sur l’ampleur des mouvements, et les pistes d’anticipation (ICCO, broyages, Londres) survivent-elles à un réexamen ?", "Can reliable probabilities on the size of moves be produced, and do the anticipation leads (ICCO, grindings, London) survive re-examination?"),
         T("Pour gérer un risque, la taille probable des mouvements compte autant que leur sens.", "To manage a risk, the likely size of moves matters as much as their direction."),
         T(f"{nr} tests : {rr} retenu, la probabilité de forte volatilité à 20 séances (P7). Le moteur est bien calibré mais fait jeu égal avec un {terme('garch')} : le gain précédent venait d’un benchmark trop faible. Le lien avec les révisions ICCO ne passe plus la correction.",
           f"{nr} tests: {rr} retained, the probability of high volatility at 20 sessions (P7). The engine is well calibrated but on a par with a {terme('garch')}: the earlier gain came from a benchmark that was too weak. The link with ICCO revisions no longer passes the correction."),
         T("Toutes les périodes historiques ont déjà été vues pendant la recherche : seul un suivi en temps réel est un test indépendant.", "Every historical period has already been seen during the research: only real-time tracking is an independent test.")),
        (T("Depuis le 20 décembre", "Since 20 December"), T("Suivi prospectif", "Live tracking"),
         T("Les prévisions tiennent-elles sur des données que personne n’a encore vues ?", "Do the forecasts hold on data nobody has seen yet?"),
         T("C’est le seul juge que la recherche ne peut pas influencer.", "It is the only judge the research cannot influence."),
         T(f"Chaque soir, la prévision est enregistrée avant l’ouverture du marché et n’est jamais modifiée. Les indicateurs de performance seront calculés à partir de {MIN_EVALUATIONS} prévisions évaluées.",
           f"Every evening, the forecast is recorded before the market opens and is never altered. Performance indicators will be computed from {MIN_EVALUATIONS} evaluated forecasts."),
         '<a href="suivi.qmd">' + T("Voir le registre", "See the register") + " →</a>"),
    ]
    lq, lp, lr, ls = T("Question", "Question"), T("Pourquoi", "Why"), T("Résultat", "Result"), T("Ce qui en découle", "What followed")
    return H('<ol class="v3-chrono">' + "".join(
        f'<li><p class="date">{d}</p><p class="titre">{t}</p><p><b>{lq}.</b> {q}</p><p><b>{lp}.</b> {p}</p><p><b>{lr}.</b> {r}</p><p class="suite"><b>{ls}.</b> {s}</p></li>'
        for d, t, q, p, r, s in etapes) + "</ol>")


# --------------------------------------------------------------------------- niveau 2 : cartographie
CIBLES_CARTE = [("sens", ("Sens du prix (hausse ou baisse)", "Price direction (up or down)")), ("rendement", ("Rendement (de combien ?)", "Return (by how much?)")),
                ("volatilite", ("Volatilité", "Volatility")), ("distribution", ("Distribution des rendements", "Return distribution")),
                ("evenement extreme", ("Événements extrêmes", "Extreme events"))]
COLONNES = [("1", "1"), ("5", "5"), ("20", "20"), ("60", "60"), ("120", "120"), ("mois", ("3-12 mois", "3-12 months"))]


def lab_carte():
    x = inv().copy()
    x["col"] = x.horizon.map(hz).where(~x.horizon.astype(str).str.contains("mois"), "mois")
    x["nuance"] = x.apply(nuance, axis=1)
    lignes = []
    for c, nom in [(k, T(*v) if isinstance(v, tuple) else v) for k, v in CIBLES_CARTE]:
        cel = []
        for col, _ in COLONNES:
            y = x[(x.cible == c) & (x.col == col)]
            if y.empty:
                cel.append('<td class="vide">–</td>')
                continue
            ret = y[y.statut == "retenu"]
            tient, nu = (ret.nuance == "").sum(), (ret.nuance != "").sum()
            cl = "tient" if tient else "nuance" if nu else "non"
            lib = (T(f"{len(ret)} retenu{'s' if len(ret) > 1 else ''}", f"{len(ret)} retained") if len(ret) else T("aucun", "none"))
            cel.append(f'<td class="{cl}" title="{e(nom)}, h = {e(col)} : {len(y)} tests">{lib}<span>{len(y)} test{"s" if len(y) > 1 else ""}</span></td>')
        lignes.append(f"<tr><th scope=\"row\">{nom}</th>{''.join(cel)}</tr>")
    tete = "".join(f'<th scope="col">{T(*l) if isinstance(l, tuple) else l}</th>' for _, l in COLONNES)
    autres = []
    for cible, nom in (("performance de strategie", ("Stratégies de tendance avec coûts", "Trend strategies with costs")), ("reaction du prix", ("Réaction du prix aux publications ICCO", "Price reaction to ICCO releases")),
                       ("revision ICCO", ("Le prix devance-t-il les révisions ICCO ?", "Does the price lead ICCO revisions?")), ("revision suivante", ("Révisions ICCO successives", "Successive ICCO revisions")),
                       ("production", ("Prévision des récoltes (Côte d’Ivoire, Ghana)", "Harvest forecasts (Côte d’Ivoire, Ghana)"))):
        y, nom = x[x.cible == cible], T(*nom)
        if len(y):
            st = y.statut.value_counts()
            autres.append(f"{nom} : {len(y)} tests, {int(st.get('retenu', 0))} {T('retenu', 'retained')}" + (T(f" ({int(st.get('remplace', 0))} remplacé par un réexamen)", f" ({int(st.get('remplace', 0))} superseded by a re-examination)") if st.get("remplace", 0) else ""))
    return H(
        f'<div class="table-large"><table class="v3-carte"><caption>{T("Horizon de prévision, en séances de bourse", "Forecast horizon, in trading sessions")}</caption><thead><tr><th></th>{tete}</tr></thead><tbody>{"".join(lignes)}</tbody></table></div>',
        '<div class="v3-legende"><span><i style="background:rgba(47,102,144,.45)"></i>' + T("au moins un résultat retenu qui tient", "at least one retained result that holds") + '</span>'
        '<span><i style="background:rgba(47,102,144,.16)"></i>' + T("retenu, puis nuancé par un contrôle ultérieur", "retained, then qualified by a later check") + '</span>'
        '<span><i style="background:#efebe5"></i>' + T("testé, rien de retenu", "tested, nothing retained") + "</span></div>",
        "<p>" + T("Hors de cette grille : ", "Outside this grid: ") + " ; ".join(autres) + ".</p>",
        source(T(f"Inventaire des {D()['chiffres']['tests']} tests de décision des cinq programmes. Une case compte des tests qui ne sont pas indépendants (mêmes années, variantes proches). L’étude initiale des huit familles (gradient boosting et forêt aléatoire, novembre 2026) n’est pas dans cet inventaire : elle n’a rien retenu non plus.",
                 f"Inventory of the {D()['chiffres']['tests']} decision tests of the five programmes. A cell counts tests that are not independent (same years, close variants). The initial eight-family study (gradient boosting and random forest, November 2026) is not in this inventory: it retained nothing either.")))


# --------------------------------------------------------------------------- niveau 2 : resultats retenus
def nom_modele(m):
    return {"arima": "ARIMA", "ets": "ETS", "gam": "GAM", "har_rv": "HAR-RV", "combinaison": T("combinaison des modèles", "model combination")}.get(m, m)


def _libelle_retenu(r):
    h = str(r["horizon"])
    s = T("séance" if h == "1" else "séances", "session" if h == "1" else "sessions")
    if r["programme"] == "Cacao Lab":
        return T(f"Volatilité à {h} {s} — {nom_modele(r['experience'].split(',')[0])}", f"Volatility at {h} {s} — {nom_modele(r['experience'].split(',')[0])}")
    if r["programme"] == "Advanced Forecasting":
        return T(f"Distribution des rendements à {h} {s} (HAR)", f"Return distribution at {h} {s} (HAR)")
    return T("Forte volatilité dans les 20 séances suivantes (P7)", "High volatility in the next 20 sessions (P7)")


def _bench(b):
    return {"har": T("HAR de référence", "reference HAR"), "distribution historique 3 ans": T("distribution historique sur 3 ans", "3-year historical distribution"),
            "freq 3ans": T("fréquence des 3 dernières années", "frequency over the last 3 years")}.get(b, b)


def _metrique(m):
    return {"gain d'erreur 2010-2026": T("erreur de prévision", "forecast error"), "CRPS": "CRPS", "gain de Brier": T("score de Brier", "Brier score")}.get(m, m)


def lab_retenus():
    x = inv()
    r = x[x.statut == "retenu"].copy()
    r["nuance"] = r.apply(nuance, axis=1)
    ordre = {"Risk Engine": 0, "Cacao Lab": 1, "Advanced Forecasting": 2}
    r = r.assign(o=r.programme.map(ordre), hh=pd.to_numeric(r.horizon, errors="coerce")).sort_values(["o", "hh", "gain"], ascending=[True, True, False])
    statut = {"": ('<span class="v3-statut retenu">' + T("tient", "holds") + "</span>", ""),
              "attribue": ('<span class="v3-statut remplace">' + T("nuancé", "qualified") + "</span> <sup>a</sup>",
                           T("le gain vient surtout des plus hauts et plus bas de la séance, absents du HAR de référence ; face à un HAR qui les utilise, l’écart est faible (contrôle ajouté après coup, Cacao Lab)",
                             "the gain comes mostly from the session’s highs and lows, absent from the reference HAR; against a HAR using them, the gap is small (check added afterwards, Cacao Lab)")),
              "releve": ('<span class="v3-statut remplace">' + T("relativisé", "qualified") + "</span> <sup>b</sup>",
                         T("le Risk Engine montre ensuite l’égalité avec un GARCH ou une EWMA : le benchmark historique était trop facile",
                           "the Risk Engine then shows parity with a GARCH or an EWMA: the historical benchmark was too easy"))}
    lignes = []
    for z in r.itertuples():
        b, n = statut[z.nuance]
        lignes.append([_libelle_retenu(z._asdict()), z.programme, _bench(z.benchmark), f"{pc(z.gain, 1, True)} <small>({_metrique(z.metrique)})</small>", pv(z.p_corrigee), b])
    gmax = max(r.gain)
    barres = "".join(f'<div class="ligne"><span class="nom">{_libelle_retenu(z._asdict())}</span><span class="piste"><i class="{"pleine" if z.nuance == "" else "claire"}" style="width:{100 * z.gain / gmax:.1f}%" title="{e(_metrique(z.metrique))} : {pc(z.gain, 1, True)}"></i></span><span class="val">{pc(z.gain, 1, True)}</span></div>' for z in r.itertuples())
    return H(
        tableau([T("Résultat", "Result"), T("Programme", "Programme"), T("Benchmark le plus dur", "Hardest benchmark"), T("Amélioration", "Improvement"), T("p corrigée", "corrected p"), T("Statut aujourd’hui", "Status today")], lignes, num={3, 4}),
        f'<p class="v3-notes"><sup>a</sup> {statut["attribue"][1]}.<br><sup>b</sup> {statut["releve"][1]}.</p>',
        f'<p class="titre-fig">{T("Amélioration face au benchmark le plus dur", "Improvement against the hardest benchmark")}</p><div class="v3-barres">{barres}</div>',
        '<div class="v3-legende"><span><i style="background:var(--v3-bleu)"></i>' + T("tient", "holds") + '</span><span><i style="background:rgba(47,102,144,.35)"></i>' + T("nuancé ou relativisé ensuite", "qualified later") + "</span></div>",
        source(T("Réduction relative de l’erreur (erreur de prévision, CRPS ou score de Brier selon la ligne) face au benchmark le plus difficile à battre, hors échantillon. Ces pourcentages ne sont pas des taux de réussite et ne se comparent pas d’une métrique à l’autre. Toutes les p sont corrigées pour tests multiples dans leur programme (Holm).",
                 "Relative error reduction (forecast error, CRPS or Brier score depending on the row) against the hardest benchmark to beat, out of sample. These percentages are not success rates and are not comparable across metrics. All p-values are corrected for multiple testing within their programme (Holm).")),
        bandeau(T("Pas retenus, mais à connaître : le lien entre le prix et les révisions de l’ICCO (retenu en V2, p corrigée 0,019 sur 2 tests) a été remplacé par un réexamen plus large (p corrigée 0,055 sur 14 tests) ; trois résultats significatifs sont tombés lors d’un contrôle prévu (Londres-New York à 5 et 20 séances, distribution HAR à 120 séances).",
                  "Not retained, but worth knowing: the link between the price and ICCO revisions (retained in V2, corrected p 0.019 over 2 tests) was superseded by a broader re-examination (corrected p 0.055 over 14 tests); three significant results fell under a planned check (London-New York at 5 and 20 sessions, HAR distribution at 120 sessions)."), classe=""))


def lab_gains_lab():
    """Cacao Lab : meilleur modele et mediane des 18 modeles face au benchmark le plus dur, par cible et horizon."""
    d = lab("lab_decisions.csv")
    rows = []
    for (c, h), g in d.groupby(["cible", "horizon"]):
        b = g.loc[g.gain_2010_2026.idxmax()]
        rows.append((c, int(h), b.modele, b.gain_2010_2026, g.gain_2010_2026.median(), bool(g.ameliore.any())))
    m = max(abs(v) for r in rows for v in (r[3], r[4]))
    out = []
    for c, h, mod, best, med, ok in sorted(rows, key=lambda r: (r[0] != "rendement", r[1])):
        s = T("séance" if h == 1 else "séances", "session" if h == 1 else "sessions")
        nom = (T("Rendement", "Return") if c == "rendement" else T("Volatilité", "Volatility")) + f", {h} {s}"
        def barre(v, cl):
            w = 50 * abs(v) / m
            pos = f"left:50%;width:{w:.1f}%" if v >= 0 else f"left:{50 - w:.1f}%;width:{w:.1f}%"
            return f'<i class="{cl}{" neg" if v < 0 else ""}" style="{pos}"></i>'
        out.append(f'<div class="ligne"><span class="nom">{nom}</span><span class="piste centre" title="{e(nom)} : {T("meilleur", "best")} {e(nom_modele(mod))} {pc(best, 1, True)}, {T("médiane", "median")} {pc(med, 1, True)}">{barre(best, "meilleur")}{barre(med, "mediane")}</span><span class="val">{pc(best, 1, True)}<small> / {pc(med, 1, True)}</small></span></div>')
    return H(f'<p class="titre-fig">{T("Cacao Lab : le meilleur des 18 modèles et la médiane, face au benchmark le plus dur (2010-2026)", "Cacao Lab: the best of the 18 models and the median, against the hardest benchmark (2010-2026)")}</p><div class="v3-barres divergent">{"".join(out)}</div>',
             '<div class="v3-legende"><span><i style="background:var(--v3-bleu)"></i>' + T("meilleur modèle (choisi après coup, donc optimiste)", "best model (picked afterwards, hence optimistic)") + '</span><span><i style="background:#b9b2a6"></i>' + T("médiane des modèles", "median of the models") + '</span><span><i style="background:var(--v3-brun-clair)"></i>' + T("moins bien que le benchmark", "worse than the benchmark") + "</span></div>",
             source(T("Gain relatif d’erreur face au benchmark le plus dur : marche aléatoire pour les rendements, HAR ou volatilité passée pour la volatilité. À droite du trait : mieux que le benchmark. Même le meilleur modèle, choisi après coup, reste proche de zéro pour les rendements.",
                      "Relative error gain against the hardest benchmark: random walk for returns, HAR or past volatility for volatility. Right of the line: better than the benchmark. Even the best model, picked afterwards, stays close to zero for returns.")))


def lab_p7():
    p, R, p7 = P(), resume_p7(), D()["p7"]
    h20 = p["horizons"]["20"]
    return H(
        '<div class="v3-tuiles">',
        tuile(T("Gain face à la fréquence passée", "Gain against past frequency"), pc(R["gain_f3"], 0), T("score de Brier, série négociable, 2012-2026", "Brier score, tradable series, 2012-2026"), True),
        tuile(T("Gain face à la persistance", "Gain against persistence"), pc(R["gain_pers"], 0), T("benchmark ajouté après le résultat, pour tenter de le réfuter", "benchmark added after the result, to try to refute it"), True),
        tuile(T("Toutes les sous-périodes", "All sub-periods"), f"{pc(p7['gain_2012_2021'], 0, True)} / {pc(p7['gain_2022_2026'], 0, True)}", T(f"2012-2021 / 2022-2026 ; sans 2024-2025 : {pc(p7['gain_sans_2024_2025'], 0, True)}", f"2012-2021 / 2022-2026; without 2024-2025: {pc(p7['gain_sans_2024_2025'], 0, True)}")),
        tuile(T("Aujourd’hui", "Today"), pc(h20["p_volatilite_haute"], 0), T(f"probabilité calculée le {date_longue(p['genere_le_utc'][:10])}, contre {pc(h20['frequence_historique_volatilite_haute'], 0)} en moyenne historique", f"probability computed on {date_longue(p['genere_le_utc'][:10])}, against a historical average of {pc(h20['frequence_historique_volatilite_haute'], 0)}"), lien="previsions.qmd#volatilite"),
        "</div>",
        "<p>" + T(f"<b>Ce que c’est.</b> La probabilité que la volatilité des 20 prochaines séances dépasse le 80<sup>e</sup> centile historique (environ un mois sur cinq). Elle vient d’un modèle {terme('har')} de la volatilité, et c’est le seul des 14 tests du Risk Engine retenu après {terme('holm')} (p corrigée {pv(p7['p_holm'])}).",
                  f"<b>What it is.</b> The probability that volatility over the next 20 sessions exceeds the historical 80th percentile (about one month in five). It comes from a {terme('har')} volatility model, and it is the only one of the Risk Engine's 14 tests retained after {terme('holm')} (corrected p {pv(p7['p_holm'])}).") + "</p>",
        "<p>" + T("<b>Sa portée concrète.</b> Savoir qu’une période agitée est probable aide à préparer un risque sans parier sur un sens : marges et couvertures d’un négociant ou d’un chocolatier, calendrier d’achats, tests de résistance. Le site la recalcule chaque soir et l’enregistre dans le suivi prospectif.",
                  "<b>Its practical reach.</b> Knowing that a turbulent period is likely helps to prepare for a risk without betting on a direction: margins and hedges for a trader or a chocolate maker, purchase timing, stress tests. The site recomputes it every evening and records it in live tracking.") + "</p>",
        "<p>" + T(f"<b>Ses limites.</b> Elle confirme surtout un fait connu, la persistance de la volatilité ; l’essentiel du gain vient de 2022-2026. Les pourcentages mesurent une baisse du {terme('brier')}, pas un taux de réussite.",
                  f"<b>Its limits.</b> It mainly confirms a known fact, the persistence of volatility; most of the gain comes from 2022-2026. The percentages measure a reduction in the {terme('brier')}, not a success rate.") + ' <a href="previsions.qmd#volatilite">' + T("Graphique, calibration et méthode", "Chart, calibration and method") + " →</a></p>")


def lab_negatifs():
    C = D()["chiffres"]
    return H("<p>" + T(f"Un résultat négatif dit : <i>avec ces données, ces méthodes et ces périodes, l’effet cherché n’apparaît pas, ou il est trop faible pour être distingué du hasard</i>. Ce n’est pas une preuve définitive que le prix est imprévisible : d’autres données, d’autres horizons ou une période plus longue pourraient changer la conclusion. Mais ces résultats ont une valeur scientifique :",
                       f"A negative result says: <i>with these data, these methods and these periods, the effect sought does not appear, or it is too small to be told apart from chance</i>. It is not definitive proof that the price is unpredictable: other data, other horizons or a longer period could change the conclusion. But these results have scientific value:") + "</p><ul>"
             + "<li>" + T(f"<b>Ils évitent les faux signaux.</b> Si aucun effet n’existait, environ {round(C['tests'] * .05)} des {C['tests']} tests passeraient le seuil de 5 % par hasard. Sans règle fixée à l’avance ni correction, on aurait pu présenter ces hasards comme des découvertes.",
                         f"<b>They prevent false signals.</b> If no effect existed, about {round(C['tests'] * .05)} of the {C['tests']} tests would pass the 5% threshold by chance. Without a rule set in advance and a correction, these flukes could have been presented as discoveries.") + "</li>"
             + "<li>" + T("<b>Ils bornent l’effet possible</b> là où les données abondent : à 1 et 5 séances, des milliers de prévisions et 18 modèles ne battent pas « le prix ne bouge pas ».",
                         "<b>They bound the possible effect</b> where data are plentiful: at 1 and 5 sessions, thousands of forecasts and 18 models do not beat “the price does not move”.") + "</li>"
             + "<li>" + T("<b>Ils orientent la recherche suivante</b> : chaque échec de la chronologie a motivé l’étape d’après.",
                         "<b>They steer the next piece of research</b>: each failure in the timeline motivated the following step.") + "</li></ul>"
             + "<p>" + T("Les raisons d’un échec ne sont pas toutes de même nature :", "The reasons for a failure are not all of the same kind:") + "</p>",
             labo_raisons().data)


# --------------------------------------------------------------------------- niveau 3 : programmes en six questions
def lab_programmes():
    V = v1()
    F = L.faits()
    lab_ = lab("lab_decisions.csv")
    g = {m: lab_[(lab_.cible == "volatilite") & (lab_.horizon == 1) & (lab_.modele == m)].gain_2010_2026.iloc[0] for m in ("arima", "ets", "har_rv", "gam")}
    g5 = lab_[(lab_.cible == "volatilite") & (lab_.horizon == 5) & (lab_.modele == "combinaison")].gain_2010_2026.iloc[0]
    h8 = inv().query("programme == 'Advanced Forecasting' and statut == 'retenu'").assign(hh=lambda d: pd.to_numeric(d.horizon)).sort_values("hh").gain.tolist()
    R = resume_p7()
    gb_fr = (f"ne bat le meilleur modèle sans facteurs sur aucune des {V['cibles']} cibles" if V["gb"] == 0
             else f"bat le meilleur modèle sans facteurs sur {V['gb']} des {V['cibles']} cibles")
    gb_en = (f"beats the best model without factors on none of the {V['cibles']} targets" if V["gb"] == 0
             else f"beats the best model without factors on {V['gb']} of the {V['cibles']} targets")
    Q = [T("Quelle question ?", "What question?"), T("Pourquoi est-elle pertinente ?", "Why does it matter?"), T("Quelles données ?", "What data?"),
         T("Comment teste-t-on ?", "How is it tested?"), T("Quels résultats ?", "What results?"), T("Que peut-on raisonnablement en conclure ?", "What can reasonably be concluded?")]
    progs = [
        ("prog-projet-principal", "Projet principal", T("de l’apprentissage automatique à l’économétrie", "from machine learning to econometrics"), [
            T("Quels facteurs expliquent le prix du cacao, et aident-ils à le prévoir de 1 à 120 séances (et de 3 à 12 mois) ?", "Which factors explain the price of cocoa, and do they help forecast it from 1 to 120 sessions (and 3 to 12 months)?"),
            T("Producteurs, négociants et chocolatiers ont intérêt à savoir si le climat, la production ou les marchés financiers annoncent les mouvements ; la crise de 2024 pose la question de ses moteurs.", "Producers, traders and chocolate makers want to know whether climate, production or financial markets announce moves; the 2024 crisis raises the question of its drivers."),
            T(f"Première version : huit familles de facteurs. Version actuelle : {F['n_cand']} variables candidates (prix, marchés liés, change, météo, géopolitique, fondamentaux), 2005-2026, chacune datée à sa publication.", f"First version: eight factor families. Current version: {F['n_cand']} candidate variables (prices, related markets, FX, weather, geopolitics, fundamentals), 2005-2026, each dated at publication."),
            T("<b>Novembre 2026</b> : gradient boosting (modèle principal) et forêt aléatoire (contrôle), contribution des familles par SHAP, neuf cibles ; laboratoire de prévision de 16 configurations ; 116 stratégies de tendance avec coûts (règles du 8 novembre, calculs en décembre). <b>Décembre 2026</b> : LASSO puis OLS, avec des valeurs p valides après sélection (sélection sur 2005-2015, effets mesurés sur 2016-2026) ; modèles autorégressifs, GARCH, HAR, régimes de Markov, hybrides ; fondamentaux ICCO à 3-12 mois. Validation chronologique annuelle, examen final sur 2022-2026, Holm ou FDR.",
              "<b>November 2026</b>: gradient boosting (main model) and random forest (control), family contributions via SHAP, nine targets; forecasting lab with 16 configurations; 116 trend strategies with costs (rules of 8 November, computed in December). <b>December 2026</b>: LASSO then OLS, with p-values valid after selection (selection on 2005-2015, effects measured on 2016-2026); autoregressive, GARCH, HAR, Markov-regime and hybrid models; ICCO fundamentals at 3-12 months. Yearly chronological validation, final exam on 2022-2026, Holm or FDR."),
            T(f"Le gradient boosting {gb_fr} ; la forêt aléatoire fait mieux sur la volatilité à 5 séances, mais c’est le modèle de contrôle et le protocole interdisait de choisir le meilleur modèle après coup : résultat exploratoire, aucun classement des familles présenté. Les 16 configurations ne battent pas la marche aléatoire ; les intervalles du gradient boosting étaient trop étroits ; la prévision directe du prix a échoué en 2024, les arbres ne pouvant pas prévoir au-delà des valeurs déjà vues. En V2, aucun modèle validé. Le prix devance les révisions de l’ICCO (ρ = −0,39, p corrigée 0,019), lien remplacé ensuite par un réexamen (p corrigée 0,055).",
              f"Gradient boosting {gb_en}; the random forest does better on 5-session volatility, but it is the control model and the protocol forbade picking the best model afterwards: an exploratory result, no family ranking presented. The 16 configurations do not beat the random walk; gradient boosting intervals were too narrow; forecasting the price directly failed in 2024, since trees cannot forecast beyond values already seen. In V2, no model validated. The price leads ICCO revisions (ρ = −0.39, corrected p 0.019), a link later superseded by a re-examination (corrected p 0.055)."),
            T("Avec ces variables et ces méthodes, le rendement du cacao n’est pas prévisible de façon démontrée ; sa volatilité dépend surtout de son propre passé. Bien ajuster le passé n’est pas une preuve : c’est la signature du surapprentissage.", "With these variables and methods, the return of cocoa is not predictable in a demonstrated way; its volatility depends mainly on its own past. Fitting the past well is not proof: it is the signature of overfitting.")]),
        ("prog-cacao-lab", "Cacao Lab", T("compétition de modèles", "model competition"), [
            T("Parmi 18 modèles, du plus simple au réseau de neurones, l’un d’eux bat-il des benchmarks simples, pour le rendement et pour la volatilité ?", "Among 18 models, from the simplest to neural networks, does any beat simple benchmarks, for returns and for volatility?"),
            T("Si l’échec du projet principal venait de modèles trop rigides, des modèles non linéaires devraient faire mieux.", "If the main project failed because its models were too rigid, non-linear models should do better."),
            T("CC=F et environ 290 variables du projet, 2005-2026 ; volatilité de Parkinson tirée des plus hauts et plus bas du deuxième contrat (Bloomberg, sous licence).", "CC=F and about 290 project variables, 2005-2026; Parkinson volatility from the second contract's highs and lows (Bloomberg, licensed)."),
            T("ARIMA, ETS, TAR, Markov switching, GARCH, HAR-RV, ridge, LASSO, elastic net, GAM, random forest, extra trees, XGBoost, LightGBM, CatBoost, SVR, LSTM, GRU et leur combinaison, sur le rendement et la volatilité à 1, 5, 20 et 60 séances, en validation année par année 2010-2026. Règle : battre tous les benchmarks en 2010-2021 et en 2022-2026, et gain significatif après Holm sur 136 tests. Contrôles : test SPA de Hansen, réplication sur la série négociable, tests anti-fuite.",
              "ARIMA, ETS, TAR, Markov switching, GARCH, HAR-RV, ridge, LASSO, elastic net, GAM, random forest, extra trees, XGBoost, LightGBM, CatBoost, SVR, LSTM, GRU and their combination, on returns and volatility at 1, 5, 20 and 60 sessions, validated year by year 2010-2026. Rule: beat every benchmark in 2010-2021 and in 2022-2026, with a significant gain after Holm over 136 tests. Checks: Hansen SPA test, replication on the tradable series, leakage tests."),
            T(f"Rendements : aucun modèle retenu. Volatilité de la séance suivante : ARIMA {pc(g['arima'], 1, True)}, ETS {pc(g['ets'], 1, True)}, HAR-RV {pc(g['har_rv'], 1, True)}, GAM {pc(g['gam'], 1, True)} d’erreur en moins face au HAR de référence, confirmé sur la série négociable ; à 5 séances, la combinaison {pc(g5, 1, True)}.",
              f"Returns: no model retained. Next-session volatility: ARIMA {pc(g['arima'], 1, True)}, ETS {pc(g['ets'], 1, True)}, HAR-RV {pc(g['har_rv'], 1, True)}, GAM {pc(g['gam'], 1, True)} less error than the reference HAR, confirmed on the tradable series; at 5 sessions, the combination {pc(g5, 1, True)}."),
            # Ecarts face au HAR sur Parkinson : cacao-lab/reports/rapport_final.md, section Lecture (controle ajoute apres coup).
            T("La volatilité à très court terme est prévisible, surtout grâce aux plus hauts et plus bas de la séance : face à un HAR qui les utilise, les écarts tombent à +1,7 % (ARIMA), +1,6 % (ETS) et −0,7 % (GAM), contrôle ajouté après coup. La complexité des modèles n’apporte rien sur la direction.",
              "Very short-term volatility is predictable, mainly thanks to the session's highs and lows: against a HAR that uses them, the gaps fall to +1.7% (ARIMA), +1.6% (ETS) and −0.7% (GAM), a check added afterwards. Model complexity adds nothing on direction.")]),
        ("prog-cacao-fundamentals", "Cacao Fundamentals", T("fondamentaux", "fundamentals"), [
            T("Les déséquilibres entre offre et demande publiés (ratio stocks/broyages, surplus ICCO, stocks certifiés ICE, production FAOSTAT) prévoient-ils le rendement à 20, 60 et 120 séances ?", "Do published supply-demand imbalances (stocks-to-grindings ratio, ICCO surplus, ICE certified stocks, FAOSTAT production) forecast returns at 20, 60 and 120 sessions?"),
            T("C’est l’explication économique classique du prix d’une matière première ; elle devrait agir à moyen terme plutôt qu’au jour le jour.", "It is the classic economic explanation of a commodity price; it should act over the medium term rather than day to day."),
            T("66 bulletins ICCO depuis 2007, stocks ICE depuis 2002, FAOSTAT, pente de la courbe, météo ; chaque valeur utilisée seulement après sa publication. Absentes faute de source publique : arrivées aux ports, broyages hors Europe, primes physiques.", "66 ICCO bulletins since 2007, ICE stocks since 2002, FAOSTAT, curve slope, weather; each value used only after publication. Missing for lack of a public source: port arrivals, grindings outside Europe, physical premiums."),
            T("10 modèles (MCO, ridge, elastic net, GAM, VAR, Markov, forêts, XGBoost, combinaison) en validation 2012-2026 ; propriétés des séries (stationnarité, cointégration) testées sur les seules données antérieures à 2012 ; Holm sur 30 tests ; scénarios descriptifs, sans valeur de prévision.", "10 models (OLS, ridge, elastic net, GAM, VAR, Markov, forests, XGBoost, combination) validated over 2012-2026; series properties (stationarity, cointegration) tested on pre-2012 data only; Holm over 30 tests; descriptive scenarios, with no forecasting value."),
            T("Aucun des 30 tests retenu : les modèles font de 1 % à 61 % d’erreur en plus que la marche aléatoire. Pas de cointégration avant 2012, donc pas de modèle à correction d’erreur.", "None of the 30 tests retained: the models make 1% to 61% more error than the random walk. No cointegration before 2012, hence no error-correction model."),
            T("Avec les données publiques disponibles, aucun effet exploitable. C’est une absence de preuve plutôt qu’une preuve d’absence : à 120 séances, il y a peu de périodes indépendantes, et les données les plus précoces manquent.", "With the public data available, no exploitable effect. It is an absence of evidence rather than evidence of absence: at 120 sessions there are few independent periods, and the earliest data are missing.")]),
        ("prog-advanced-forecasting", "Advanced Forecasting", T("données nouvelles et méthodes avancées", "new data and advanced methods"), [
            T("Des données plus précoces ou différentes (pluie, satellites, options, surprises) ou des méthodes adaptatives donnent-elles un avantage ?", "Do earlier or different data (rainfall, satellites, options, surprises) or adaptive methods give an edge?"),
            T("Si l’information publique est déjà dans le prix, seul un signal plus précoce (la récolte prévue avant les annonces) ou différent (les anticipations des options) pourrait aider.", "If public information is already in the price, only an earlier signal (the harvest forecast before announcements) or a different one (option-market expectations) could help."),
            T("Pluie CHIRPS, NASA POWER, indices de végétation MODIS (NDVI, EVI), zones de culture MapSPAM, FAOSTAT, 49 éditions ICCO, volatilité implicite des options, CC=F.", "CHIRPS rainfall, NASA POWER, MODIS vegetation indices (NDVI, EVI), MapSPAM crop zones, FAOSTAT, 49 ICCO editions, option implied volatility, CC=F."),
            T("27 hypothèses figées avant calcul (empreinte SHA-256), Holm ; prévision des récoltes ivoirienne et ghanéenne, surprises agricoles, dérive après publication ICCO, volatilité implicite, classifieur sélectif, tendance (TSMOM), moyenne dynamique de modèles (DMA), distributions. Placebo ajouté après un résultat, pour le réfuter.",
              "27 hypotheses frozen before computation (SHA-256 hash), Holm; Ivorian and Ghanaian harvest forecasting, agricultural surprises, drift after ICCO releases, implied volatility, selective classifier, trend (TSMOM), dynamic model averaging (DMA), distributions. Placebo added after a result, to refute it."),
            T(f"Les prévisions de récolte ne battent pas « production inchangée » ; rien sur la direction. Retenu : la distribution HAR bat la distribution historique à 1, 5 et 20 séances ({', '.join(pc(v, 1, True) for v in h8)} de CRPS). À 120 séances, le placebo fait aussi bien : non retenu.",
              f"Harvest forecasts do not beat “unchanged production”; nothing on direction. Retained: the HAR distribution beats the historical distribution at 1, 5 and 20 sessions ({', '.join(pc(v, 1, True) for v in h8)} CRPS). At 120 sessions the placebo does as well: not retained."),
            T("Confirmation que la dispersion des prix est prévisible, pas une découverte. Le Risk Engine montre ensuite que le gain disparaît face à un GARCH ou une EWMA.", "Confirmation that price dispersion is predictable, not a discovery. The Risk Engine then shows the gain vanishes against a GARCH or an EWMA.")]),
        ("prog-risk-engine", "Risk Engine", T("prévisions probabilistes et risques", "probabilistic forecasts and risk"), [
            T("Peut-on produire des probabilités fiables sur l’ampleur des mouvements (intervalles, mouvements extrêmes, forte volatilité) ? Les pistes d’anticipation (révisions ICCO, broyages européens, Londres-New York) résistent-elles ?", "Can reliable probabilities on the size of moves be produced (intervals, extreme moves, high volatility)? Do the anticipation leads (ICCO revisions, European grindings, London-New York) hold up?"),
            T("Pour gérer un risque, la taille probable des mouvements compte autant que leur sens.", "To manage a risk, the likely size of moves matters as much as their direction."),
            T("Série négociable de New York (Bloomberg) et série publique CC=F, Londres, éditions ICCO, broyages ECA, 2012-2026.", "New York tradable series (Bloomberg) and public CC=F series, London, ICCO editions, ECA grindings, 2012-2026."),
            T("Moteur HAR avec trois formes de distribution (normale, Student, résidus historiques filtrés) ; 14 tests, Holm, protocole figé ; benchmarks GARCH-t, EWMA, fréquences passées et persistance (ajoutée pour réfuter P7) ; contrôles de réfutation fixés avant leur calcul.", "HAR engine with three distribution shapes (normal, Student t, filtered historical residuals); 14 tests, Holm, frozen protocol; GARCH-t, EWMA, past-frequency and persistence benchmarks (the latter added to refute P7); refutation checks set before being computed."),
            # Chiffres ECA, ICCO et Londres : cacao-risk-engine/reports/rapport_resultats.md (resume).
            T(f"Retenu : P7, score de Brier {pc(R['gain_f3'], 0)} plus bas que la fréquence passée et {pc(R['gain_pers'], 0)} plus bas que la persistance. Moteur bien calibré, mais à égalité avec GARCH et EWMA. Révisions ICCO : p corrigée 0,055. Broyages européens : p = 0,07. Londres-New York : non robuste aux changements d’échéance.",
              f"Retained: P7, Brier score {pc(R['gain_f3'], 0)} lower than past frequency and {pc(R['gain_pers'], 0)} lower than persistence. Well-calibrated engine, but on a par with GARCH and EWMA. ICCO revisions: corrected p 0.055. European grindings: p = 0.07. London-New York: not robust to contract rolls."),
            T("La forte volatilité est anticipable parce qu’elle persiste : utile pour gérer un risque, pas pour parier sur un sens. Les signaux d’anticipation du marché ne résistent pas à un réexamen plus large.", "High volatility can be anticipated because it persists: useful for managing a risk, not for betting on a direction. Market-anticipation signals do not survive a broader re-examination.")]),
    ]
    out = []
    for ident, prog, sous, rep in progs:
        n, k = n_tests(prog)
        out.append(f'<details class="v3-methode v3-prog" id="{ident}"><summary>{prog} — {sous} <span class="compte">{n} tests · {k} {T("retenu" + ("s" if k > 1 else ""), "retained")}</span></summary><dl>'
                   + "".join(f"<dt>{q}</dt><dd>{r}</dd>" for q, r in zip(Q, rep)) + "</dl></details>")
    return H("".join(out))


# --------------------------------------------------------------------------- niveau 3 : rigueur
def lab_correlation():
    c = [(T("Corrélation", "Correlation"), T("Deux séries bougent ensemble.", "Two series move together."),
          T("Les positions des fonds accompagnent le prix ; le prix et les révisions de l’ICCO sont liés (ρ = −0,39).", "Fund positions go along with the price; the price and ICCO revisions are related (ρ = −0.39).")),
         (T("Causalité", "Causation"), T("L’une provoque l’autre.", "One causes the other."),
          T("Jamais établie ici : aucune expérience ne fait varier un facteur toutes choses égales par ailleurs. Aucun coefficient du site ne prouve une cause.", "Never established here: no experiment varies a factor all else equal. No coefficient on the site proves a cause.")),
         (T("Prédiction", "Prediction"), T("Une information connue aujourd’hui améliore la prévision de demain, hors échantillon.", "Information known today improves tomorrow's forecast, out of sample."),
          T("C’est le critère des tests de décision. Le lien ICCO est une corrélation sans pouvoir prédictif démontré : il ne prévoit pas la révision suivante hors échantillon.", "It is the criterion of the decision tests. The ICCO link is a correlation without demonstrated predictive power: it does not forecast the next revision out of sample."))]
    return H('<div class="v3-trois">' + "".join(f'<div><p class="q">{t}</p><p class="sq">{d}</p><p>{x}</p></div>' for t, d, x in c) + "</div>")


def lab_limites():
    # Fenetres de 60 seances et instabilite ARIMA/ETS : cacao-lab/reports/rapport_final.md, section 4.
    L_ = [T("<b>Refonte décidée après coup.</b> Le passage au LASSO a été décidé après avoir vu les résultats de la première version (protocole, point 19) : ses conclusions ne sont pas une confirmation indépendante.", "<b>Redesign decided afterwards.</b> The switch to LASSO was decided after seeing the first version’s results (protocol, point 19): its conclusions are not an independent confirmation."),
          T("<b>Tests non indépendants.</b> Les 499 tests réutilisent la même histoire des prix et souvent les mêmes années ; ce ne sont pas 499 expériences.", "<b>Non-independent tests.</b> The 499 tests reuse the same price history and often the same years; they are not 499 experiments."),
          T("<b>Pas de période vierge.</b> 2022-2026 a servi dans le projet principal à choisir des variables et des modèles ; les laboratoires l’utilisent comme seconde sous-période, pas comme test indépendant.", "<b>No untouched period.</b> 2022-2026 was used in the main project to choose variables and models; the labs use it as a second sub-period, not as an independent test."),
          T("<b>Peu de fenêtres aux longs horizons.</b> Sur 17 ans, environ 70 fenêtres indépendantes de 60 séances : des écarts de ±5 % ne s’y distinguent pas du bruit.", "<b>Few windows at long horizons.</b> Over 17 years, about 70 independent 60-session windows: gaps of ±5% cannot be told apart from noise."),
          T("<b>Relations instables.</b> ARIMA et ETS font 24 à 28 % mieux que le HAR à 20 et 60 séances en 2022-2026, mais 12 à 25 % moins bien en 2010-2021.", "<b>Unstable relations.</b> ARIMA and ETS do 24-28% better than the HAR at 20 and 60 sessions in 2022-2026, but 12-25% worse in 2010-2021."),
          T("<b>Corrections partielles.</b> Holm et FDR protègent la règle de décision de chaque programme, pas les lectures faites après coup ni l’ensemble des programmes.", "<b>Partial corrections.</b> Holm and FDR protect each programme's decision rule, not readings made afterwards nor the set of programmes as a whole."),
          T("<b>Données.</b> Une partie est sous licence (Bloomberg : seuls des agrégats sont publiés) ; la série publique CC=F saute aux changements d’échéance ; arrivées aux ports, consensus d’analystes et primes physiques manquent.", "<b>Data.</b> Part is licensed (Bloomberg: only aggregates are published); the public CC=F series jumps at contract rolls; port arrivals, analyst consensus and physical premiums are missing.")]
    return H("<ul>" + "".join(f"<li>{x}</li>" for x in L_) + "</ul>")


def lab_amendements():
    a = [("Advanced Forecasting", "A1", "19/12/2026", T("avant calcul", "before computation"), T("précise H5 (un seul modèle décisionnel), le TSMOM, la DMA et H8 à 1 séance", "clarifies H5 (a single decision model), TSMOM, DMA and H8 at 1 session")),
         ("Advanced Forecasting", "A2", "19/12/2026", T("avant calcul", "before computation"), T("date de décision des récoltes, délai de publication FAOSTAT, benchmark le plus dur choisi en défaveur du modèle", "harvest decision date, FAOSTAT publication lag, hardest benchmark chosen against the model")),
         ("Advanced Forecasting", "A3", "19/12/2026", T("après un résultat", "after a result"), T("placebo : un horizon n’est retenu que si le bruit ne bat pas lui-même le benchmark ; retire 120 séances", "placebo: a horizon is retained only if noise does not itself beat the benchmark; removes 120 sessions")),
         ("Risk Engine", "A1", "20/12/2026", T("avant résultat", "before results"), T("règle de nettoyage de la série publique ; score logarithmique non calculé", "cleaning rule for the public series; log score not computed")),
         ("Risk Engine", "A2", "20/12/2026", T("après les premiers résultats", "after first results"), T("correction d’échelle de la simulation des franchissements (descriptive, P6 jugé selon le protocole) ; benchmark de persistance pour tenter de réfuter P7", "scale correction of the crossing simulation (descriptive, P6 judged per protocol); persistence benchmark to try to refute P7")),
         ("Risk Engine", "A3", "20/12/2026", T("après un résultat", "after a result"), T("contrôles de réfutation de Londres-New York : déclaré non robuste", "refutation checks for London-New York: declared not robust")),
         ("Cacao Lab", "—", "19/12/2026", T("après un résultat", "after a result"), T("comparaison au HAR sur Parkinson, rapportée sans changer la décision", "comparison with the Parkinson HAR, reported without changing the decision"))]
    return H(tableau([T("Programme", "Programme"), T("Amendement", "Amendment"), T("Date", "Date"), T("Écrit", "Written"), T("Contenu", "Content")], [list(x) for x in a]),
             source(T("Sources : fichiers amendements.md et rapports de chaque laboratoire. Tout amendement écrit après un résultat ne pouvait que retirer une conclusion, jamais en ajouter. Les protocoles des laboratoires avancé et de risque sont figés par une empreinte SHA-256 ; ceux du projet principal datent chaque règle avant le calcul (protocole.md).",
                      "Sources: each lab's amendements.md file and report. Any amendment written after a result could only remove a conclusion, never add one. The advanced and risk lab protocols are frozen by a SHA-256 hash; the main project's protocol dates each rule before computation (protocole.md).")))


def lab_prospectif():
    return H("<p>" + T(f"Pendant la recherche, chaque période historique a été vue, même indirectement : un chercheur qui choisit son modèle après avoir vu 2022-2026 ne peut plus tester honnêtement sur 2022-2026. Depuis le 20 décembre 2026, le site enregistre chaque soir ses prévisions <b>avant</b> l’ouverture de la séance concernée, avec leur heure réelle, sans jamais les modifier, puis les compare au prix observé. Les indicateurs (couverture des intervalles, erreur, CRPS) seront publiés à partir de {MIN_EVALUATIONS} prévisions évaluées, pour éviter de juger sur quelques jours.",
                       f"During the research, every historical period was seen, even indirectly: a researcher who picks a model after seeing 2022-2026 can no longer test honestly on 2022-2026. Since 20 December 2026, the site records its forecasts every evening <b>before</b> the relevant session opens, with their real time, never alters them, then compares them with the observed price. Indicators (interval coverage, error, CRPS) will be published from {MIN_EVALUATIONS} evaluated forecasts, to avoid judging on a few days.")
             + ' <a href="suivi.qmd">' + T("Suivi prospectif", "Live tracking") + " →</a></p>")


# --------------------------------------------------------------------------- glossaire et references
GLOSSAIRE = {
    "marche": (("marche aléatoire", "random walk"),
               ("Benchmark qui prévoit que le prix restera celui du jour (variation attendue nulle). Le battre durablement est la condition minimale pour prétendre prévoir le prix.",
                "Benchmark that forecasts the price will stay at today's level (zero expected change). Durably beating it is the minimum condition for claiming to forecast the price.")),
    "benchmark": (("benchmark", "benchmark"),
                  ("Prévision de référence simple : marche aléatoire, moyenne historique, volatilité passée, fréquence passée, persistance. Un modèle n’est utile que s’il fait mieux ; le « benchmark le plus dur » est le meilleur d’entre eux.",
                   "Simple reference forecast: random walk, historical mean, past volatility, past frequency, persistence. A model is only useful if it does better; the “hardest benchmark” is the best of them.")),
    "hors": (("validation hors échantillon", "out-of-sample validation"),
             ("Le modèle est estimé sur les années passées seulement, puis jugé sur l’année suivante, qu’il n’a jamais vue ; on avance d’un an et on recommence (walk-forward). Elle imite une prévision réelle.",
              "The model is estimated on past years only, then judged on the following year, which it has never seen; then it moves forward one year and repeats (walk-forward). It mimics a real forecast.")),
    "fuite": (("fuite de données", "data leakage"),
              ("Utiliser, pour une prévision, une information qui n’était pas encore connue à ce moment (statistique publiée plus tard, période de test qui chevauche l’entraînement). Elle rend les résultats trop beaux. Parades : dates de publication, écart entre entraînement et test, tests où du bruit remplace le futur.",
               "Using, for a forecast, information that was not yet known at that time (a statistic published later, a test period overlapping training). It makes results look too good. Safeguards: publication dates, a gap between training and test, tests where noise replaces the future.")),
    "lasso": (("LASSO", "LASSO"),
              ("Régression qui pénalise la taille des coefficients et met à zéro ceux des variables qui n’aident pas. Sert à trier des centaines de variables candidates.",
               "Regression that penalises the size of coefficients and sets to zero those of variables that do not help. Used to sort hundreds of candidate variables.")),
    "har": (("HAR", "HAR"),
            ("Modèle qui prévoit la volatilité future à partir des volatilités moyennes récentes sur plusieurs durées (par exemple 5, 20 et 60 séances). Simple et difficile à battre.",
             "Model that forecasts future volatility from recent average volatilities over several durations (for example 5, 20 and 60 sessions). Simple and hard to beat.")),
    "garch": (("GARCH", "GARCH"),
              ("Modèle où la variance du jour dépend des chocs et de la variance de la veille : les périodes agitées se suivent.",
               "Model in which today's variance depends on yesterday's shocks and variance: turbulent periods follow one another.")),
    "crps": (("CRPS", "CRPS"),
             ("Écart entre une distribution prévue et la valeur observée, dans l’unité de la variable. Plus il est bas, mieux c’est ; il récompense à la fois la justesse et la précision de la distribution.",
              "Gap between a forecast distribution and the observed value, in the variable's unit. The lower, the better; it rewards both the accuracy and the sharpness of the distribution.")),
    "brier": (("score de Brier", "Brier score"),
              ("Erreur quadratique moyenne d’une probabilité : on compare la probabilité annoncée (entre 0 et 1) à ce qui s’est produit (0 ou 1). Plus il est bas, mieux c’est. Un gain de 56 % signifie un score 56 % plus bas que celui du benchmark, pas 56 % de réussite.",
               "Mean squared error of a probability: the stated probability (between 0 and 1) is compared with what happened (0 or 1). The lower, the better. A 56% gain means a score 56% lower than the benchmark's, not 56% success.")),
    "holm": (("correction de Holm", "Holm correction"),
             ("Quand on fait beaucoup de tests, certains passent le seuil par hasard. La correction de Holm relève les seuils pour garder à 5 % la probabilité d’au moins un faux positif dans la famille de tests. La « p corrigée » se compare à 5 %.",
              "When many tests are run, some pass the threshold by chance. The Holm correction raises the thresholds to keep at 5% the probability of at least one false positive in the family of tests. The “corrected p” is compared with 5%.")),
    "prospectif": (("suivi prospectif", "live tracking"),
                   ("Enregistrement des prévisions avant que le résultat soit connu, sans modification possible. C’est le seul test que la recherche ne peut pas influencer.",
                    "Recording forecasts before the outcome is known, with no possible change. It is the only test the research cannot influence.")),
}


def lab_glossaire():
    return H('<dl class="v3-glossaire">' + "".join(f'<dt id="g-{k}">{T(*v[0])}</dt><dd>{T(*v[1])}</dd>' for k, v in GLOSSAIRE.items()) + "</dl>")


# Ouvrages de reference des methodes effectivement employees dans les protocoles et rapports des cinq programmes.
REFERENCES = [
    ("Tibshirani, R. (1996). Regression shrinkage and selection via the lasso. <i>Journal of the Royal Statistical Society B</i>, 58(1), 267-288.", ("LASSO", "LASSO")),
    ("Breiman, L. (2001). Random forests. <i>Machine Learning</i>, 45(1), 5-32.", ("forêt aléatoire", "random forest")),
    ("Friedman, J. H. (2001). Greedy function approximation: a gradient boosting machine. <i>Annals of Statistics</i>, 29(5), 1189-1232.", "gradient boosting"),
    ("Lundberg, S. M., Lee, S.-I. (2017). A unified approach to interpreting model predictions. <i>Advances in Neural Information Processing Systems</i>, 30.", "SHAP"),
    ("Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. <i>Journal of Econometrics</i>, 31(3), 307-327.", "GARCH"),
    ("Corsi, F. (2009). A simple approximate long-memory model of realized volatility. <i>Journal of Financial Econometrics</i>, 7(2), 174-196.", "HAR"),
    ("Parkinson, M. (1980). The extreme value method for estimating the variance of the rate of return. <i>Journal of Business</i>, 53(1), 61-65.", ("volatilité haut-bas", "high-low volatility")),
    ("Hamilton, J. D. (1989). A new approach to the economic analysis of nonstationary time series and the business cycle. <i>Econometrica</i>, 57(2), 357-384.", ("régimes de Markov", "Markov regimes")),
    ("Engle, R. F., Granger, C. W. J. (1987). Co-integration and error correction. <i>Econometrica</i>, 55(2), 251-276.", ("cointégration", "cointegration")),
    ("Johansen, S. (1991). Estimation and hypothesis testing of cointegration vectors in Gaussian vector autoregressive models. <i>Econometrica</i>, 59(6), 1551-1580.", ("cointégration", "cointegration")),
    ("Newey, W. K., West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. <i>Econometrica</i>, 55(3), 703-708.", ("erreurs robustes", "robust errors")),
    ("Holm, S. (1979). A simple sequentially rejective multiple test procedure. <i>Scandinavian Journal of Statistics</i>, 6(2), 65-70.", ("tests multiples", "multiple testing")),
    ("Benjamini, Y., Hochberg, Y. (1995). Controlling the false discovery rate. <i>Journal of the Royal Statistical Society B</i>, 57(1), 289-300.", ("tests multiples (FDR)", "multiple testing (FDR)")),
    ("Diebold, F. X., Mariano, R. S. (1995). Comparing predictive accuracy. <i>Journal of Business & Economic Statistics</i>, 13(3), 253-263.", ("comparaison de prévisions", "forecast comparison")),
    ("Harvey, D., Leybourne, S., Newbold, P. (1997). Testing the equality of prediction mean squared errors. <i>International Journal of Forecasting</i>, 13(2), 281-291.", ("comparaison de prévisions", "forecast comparison")),
    ("Hansen, P. R. (2005). A test for superior predictive ability. <i>Journal of Business & Economic Statistics</i>, 23(4), 365-380.", "SPA"),
    ("Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. <i>Monthly Weather Review</i>, 78(1), 1-3.", ("score de Brier", "Brier score")),
    ("Gneiting, T., Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. <i>Journal of the American Statistical Association</i>, 102(477), 359-378.", "CRPS"),
    ("Kupiec, P. H. (1995). Techniques for verifying the accuracy of risk measurement models. <i>Journal of Derivatives</i>, 3(2), 73-84.", ("calibration des queues", "tail calibration")),
    ("Barone-Adesi, G., Giannopoulos, K., Vosper, L. (1999). VaR without correlations for portfolios of derivative securities. <i>Journal of Futures Markets</i>, 19(5), 583-602.", ("simulation historique filtrée", "filtered historical simulation")),
    ("Moskowitz, T. J., Ooi, Y. H., Pedersen, L. H. (2012). Time series momentum. <i>Journal of Financial Economics</i>, 104(2), 228-250.", ("tendance", "trend")),
    ("Koijen, R. S. J., Moskowitz, T. J., Pedersen, L. H., Vrugt, E. B. (2018). Carry. <i>Journal of Financial Economics</i>, 127(2), 197-225.", "carry"),
    ("Bailey, D. H., López de Prado, M. (2014). The deflated Sharpe ratio. <i>Journal of Portfolio Management</i>, 40(5), 94-107.", ("Sharpe dégonflé", "deflated Sharpe")),
    ("Raftery, A. E., Kárný, M., Ettler, P. (2010). Online prediction under model uncertainty via dynamic model averaging. <i>Technometrics</i>, 52(1), 52-66.", "DMA"),
    ("Koop, G., Korobilis, D. (2012). Forecasting inflation using dynamic model averaging. <i>International Economic Review</i>, 53(3), 867-886.", "DMA"),
]


def lab_references():
    return H('<ol class="v3-refs">' + "".join(f'<li>{r} <span class="usage">— {T(*u) if isinstance(u, tuple) else u}</span></li>' for r, u in sorted(REFERENCES)) + "</ol>",
             source(T("Ouvrages de référence des méthodes employées dans les protocoles des cinq programmes. Le projet applique ces méthodes aux données du cacao ; il ne reproduit pas les résultats de ces articles. Sources de données : ICE Futures US et Europe, Yahoo Finance, Bloomberg (sous licence), ICCO, FAOSTAT, ECA, CHIRPS, NASA POWER, MODIS, MapSPAM.",
                      "Reference works for the methods used in the protocols of the five programmes. The project applies these methods to cocoa data; it does not reproduce these papers' results. Data sources: ICE Futures US and Europe, Yahoo Finance, Bloomberg (licensed), ICCO, FAOSTAT, ECA, CHIRPS, NASA POWER, MODIS, MapSPAM.")))
