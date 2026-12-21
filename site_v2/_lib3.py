"""Contenu calcule des pages V3 (previsions, suivi prospectif, laboratoire, anticipations) et des encadres V3
ajoutes aux pages existantes.

Les titres et le texte redactionnel sont dans _textes3.py ; ce module produit les tuiles, tableaux, graphiques
(conteneurs remplis par v3/*.js) et les phrases qui contiennent des chiffres. Aucun chiffre n'est saisi a la main,
sauf mention explicite d'un rapport de laboratoire, avec sa source.

Donnees lues :
- data/live/v3/ : prevision courante, registres evalues, synthese des laboratoires (ecrits par scripts/41_actualiser_v3.py) ;
- data/labos/   : copies en lecture des resultats des laboratoires (scripts/42_copier_labos.py) ;
- data/live/cc_f.parquet : cours CC=F.
La langue est celle fixee par _lib.langue().
"""
import html
import json
import sys
from datetime import date, datetime
from functools import lru_cache

import numpy as np
import pandas as pd
from IPython.display import HTML

import _lib as L

sys.path.insert(0, str(L.RACINE / "src"))
from cacao.v3.config import FRAICHEUR_MAX_JOURS, LABOS, SORTIE  # noqa: E402
from cacao.v3.public import serie_publique  # noqa: E402


# --------------------------------------------------------------------------- mise en forme
def T(fr, en):
    return en if L.LANG == "en" else fr


def H(*morceaux) -> HTML:
    return HTML("\n".join(morceaux))


def nf(x, d=0):
    if x is None:
        return "–"
    s = f"{x:,.{d}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", "\u202f") if L.LANG == "fr" else s


def pc(x, d=1, signe=False):
    if x is None:
        return "–"
    s = f"{100 * x:+.{d}f}" if signe else f"{100 * x:.{d}f}"
    s = s.replace("-", "\u2212")
    return (s.replace(".", ",") + "\u202f%") if L.LANG == "fr" else s + "%"


def pv(p):
    if p is None:
        return "–"
    s = "< 0,001" if p < .001 else f"{p:.3f}".replace(".", ",")
    return s.replace(",", ".") if L.LANG == "en" else s


def date_longue(s):
    d = datetime.strptime(s[:10], "%Y-%m-%d")
    mois = (["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"] if L.LANG == "fr"
            else ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"])
    return f"{d.day} {mois[d.month - 1]} {d.year}" if L.LANG == "fr" else f"{mois[d.month - 1]} {d.day}, {d.year}"


def date_courte(s):
    d = datetime.strptime(s[:10], "%Y-%m-%d")
    return f"{d:%d/%m/%Y}" if L.LANG == "fr" else f"{d:%Y-%m-%d}"


def horodatage(s):
    d = datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    return f"{date_longue(s[:10])}, {d:%H:%M} UTC"


def e(s):
    return html.escape(str(s))


def tuile(t, v, s="", forte=False, lien=None):
    v = f'<a href="{lien}">{v}</a>' if lien else v
    return f'<div class="v3-tuile{" forte" if forte else ""}"><div class="t">{t}</div><div class="v">{v}</div><div class="s">{s}</div></div>'


def tableau(entetes, lignes, num=(), legende=None, classe=""):
    th = "".join(f'<th class="n">{h}</th>' if i in num else f"<th>{h}</th>" for i, h in enumerate(entetes))
    tr = "".join("<tr>" + "".join(f'<td class="n{" " + c[1] if isinstance(c, tuple) else ""}">{c[0] if isinstance(c, tuple) else c}</td>' if i in num
                                  else f"<td>{c}</td>" for i, c in enumerate(l)) + "</tr>" for l in lignes)
    cap = f"<caption>{legende}</caption>" if legende else ""
    return f'<div class="table-large"><table class="res {classe}">{cap}<thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def statut_badge(s):
    lib = {"retenu": T("retenu", "retained"), "negatif": T("négatif", "negative"), "non robuste": T("non robuste", "not robust"),
           "remplace": T("remplacé", "superseded"), "non realisable": T("non réalisable", "not feasible"), "prospective": T("prospective", "prospective"),
           "retrospective": T("rétrospective", "retrospective"), "horizon entame": T("horizon entamé", "horizon already started")}.get(s, s)
    return f'<span class="v3-statut {s.replace(" ", "-")}">{lib}</span>'


def source(s):
    return f'<p class="v3-source">{s}</p>'


def bandeau(texte, classe="maj", etiquette=None):
    et = f'<p><span class="etiquette">{etiquette}</span></p>' if etiquette else ""
    return f'<div class="v3-bandeau {classe}">{et}<p>{texte}</p></div>'


def barres_attr(items, **opt):
    return html.escape(json.dumps({"items": items, **opt}, ensure_ascii=False), quote=True)


def legende(*items):
    """items : (couleur, texte, trait)"""
    cl = ' class="trait"'
    return '<div class="v3-legende">' + "".join(f'<span><i{cl if trait else ""} style="background:{c}"></i>{t}</span>' for c, t, trait in items) + "</div>"


def graphique(ident, titre=None, style=""):
    t = f'<p class="titre-fig">{titre}</p>' if titre else ""
    st = f' style="{style}"' if style else ""
    return t + f'<div class="v3-graph" id="{ident}"{st}></div>'


# --------------------------------------------------------------------------- donnees
@lru_cache(None)
def P():
    return json.loads((SORTIE / "prevision_courante.json").read_text(encoding="utf-8"))


@lru_cache(None)
def D():
    return json.loads((SORTIE / "site_donnees.json").read_text(encoding="utf-8"))


@lru_cache(None)
def lab(f):
    return pd.read_csv(LABOS / f)


@lru_cache(None)
def holm():
    return lab("risk_decisions.csv").set_index("test")["p_holm"].to_dict()


@lru_cache(None)
def marche():
    d = serie_publique()
    c, r = d["prix"], d["r"].dropna()
    return {"var1": c.iloc[-1] / c.iloc[-2] - 1, "var20": c.iloc[-1] / c.iloc[-21] - 1, "vol20": float(r.iloc[-20:].std() * np.sqrt(252))}


def frequences_10():
    sc = lab("risk_m2_scores.csv").query("serie == 'negociable' and methode == 'moteur'").set_index("evenement")
    return sc.loc["touche20_0.1", "frequence_observee"], sc.loc["abs20_0.1", "frequence_observee"]


def resume_p7():
    s = {r["serie"] + "/" + r["methode"]: r for r in D()["p7"]["scores"]}
    n = s["negociable/moteur"]["brier"]
    return {"brier": n, "freq3": s["negociable/freq_3ans"]["brier"], "freq_tr": s["negociable/freq_entrainement"]["brier"],
            "pers": s["negociable/persistance_A2"]["brier"], "gain_f3": 1 - n / s["negociable/freq_3ans"]["brier"],
            "gain_tr": 1 - n / s["negociable/freq_entrainement"]["brier"], "gain_pers": 1 - n / s["negociable/persistance_A2"]["brier"],
            "pub_f3": 1 - s["public/moteur"]["brier"] / s["public/freq_3ans"]["brier"], "s": s}


# --------------------------------------------------------------------------- scripts et fraicheur
def _racine():
    return "../" if L.LANG == "en" else ""


def scripts(*donnees, outils=()) -> HTML:
    """Fichiers de donnees (v3/donnees/) puis outils (v3/), puis v3.js. Places en fin de page."""
    r = _racine()
    tags = [f'<script src="{r}v3/donnees/{f}"></script>' for f in donnees] + [f'<script src="{r}v3/{f}"></script>' for f in (*outils, "v3.js")]
    return HTML("".join(tags))


def fraicheur() -> HTML:
    """Avertissement d'anciennete : a la construction (si les cours ont deja plus de N jours) et chez le lecteur
    (v3/fraicheur.js compare la date du dernier cours a la date de consultation)."""
    p = P()
    calc = p["genere_le_utc"].replace("T", " ").replace("Z", " UTC")
    tag = f'<script src="{_racine()}v3/fraicheur.js" data-derniere="{p["derniere_seance_fichier"]}" data-max="{FRAICHEUR_MAX_JOURS}" data-calcul="{calc}"></script>'
    j = (date.today() - datetime.strptime(p["derniere_seance_fichier"], "%Y-%m-%d").date()).days
    if j > FRAICHEUR_MAX_JOURS:
        tag += (f'<div class="v3-bandeau alerte v3-fraicheur"><p><b>{T("Données anciennes", "Stale data")}</b> : '
                f'{T("le dernier cours disponible date du", "the latest available price is from")} {date_longue(p["derniere_seance_fichier"])} '
                f'({j} {T("jours", "days")}). {T("Les prévisions ne sont pas à jour.", "The forecasts are not up to date.")}</p></div>')
    return HTML(tag)


ETQ = lambda: T("Actualisation V3, décembre 2026", "V3 update, December 2026")  # noqa: E731


def maj(fr, en) -> HTML:
    """Encadre date ajoute a une page existante."""
    return HTML(bandeau(T(fr, en), etiquette=ETQ()))


# =========================================================================== Previsions & Risques
def prev_synthese():
    p, h = P(), P()["horizons"]
    q20 = h["20"]["prix_quantiles"]
    statut = (T("prévision prospective : émise avant l'ouverture de la première séance de l'horizon", "prospective forecast: issued before the first session of the horizon opened")
              if p["statut_emission"] == "prospective" else T("émise après le début de l'horizon : ce n'est pas une prévision prospective", "issued after the horizon started: not a prospective forecast"))
    return H('<div class="v3-tuiles">',
             tuile(T("Dernier prix disponible", "Latest available price"), nf(p["prix_reference"]) + " $/t", T(f"clôture du {date_longue(p['date_reference'])} (New York, 13 h 30)", f"close of {date_longue(p['date_reference'])} (New York, 1:30 pm)"), True),
             tuile(T("Prévisions calculées le", "Forecasts computed on"), date_courte(p["genere_le_utc"]), horodatage(p["genere_le_utc"]).split(", ")[1] + " · " + T("heure réelle du calcul", "actual computation time")),
             tuile(T("Intervalle à 80 %, 20 séances", "80% interval, 20 sessions"), f"{nf(q20['0.100'])} – {nf(q20['0.900'])}", T(f"échéance estimée : {date_longue(h['20']['echeance_estimee'])}", f"estimated horizon date: {date_longue(h['20']['echeance_estimee'])}")),
             tuile(T("Forte volatilité dans les 20 prochaines séances", "High volatility over the next 20 sessions"), pc(h["20"]["p_volatilite_haute"], 0),
                   T(f"probabilité estimée ; fréquence historique {pc(h['20']['frequence_historique_volatilite_haute'], 0)}", f"estimated probability; historical frequency {pc(h['20']['frequence_historique_volatilite_haute'], 0)}"), True, "#volatilite"),
             tuile(T("Volatilité prévue (20 séances)", "Forecast volatility (20 sessions)"), pc(h["20"]["vol_annualisee"], 0), T("annualisée", "annualised")),
             "</div>",
             f'<p class="v3-source">{T("Statut", "Status")} : {statut}. {T("Modèle", "Model")} : {e(p["version_modele"])} ({T("régression HAR de la volatilité, distribution des résidus historiques filtrés, sans dérive", "HAR volatility regression, filtered historical residual distribution, no drift")}). '
             f'{T("Données", "Data")} : {e(p["source"])}, {T("dernière séance du fichier", "latest session in file")} {date_longue(p["derniere_seance_fichier"])}. '
             f'{T("Le prix central est le prix de référence : faute de signal directionnel démontré, la médiane prévue reste à ce niveau.", "The central price is the reference price: with no demonstrated directional signal, the forecast median stays at that level.")}</p>')


def prev_eventail():
    return H(graphique("v3-eventail", T("Cacao à New York (CC=F) : prix de clôture et intervalles de prédiction à 1, 5 et 20 séances", "Cocoa in New York (CC=F): closing price and prediction intervals at 1, 5 and 20 sessions")),
             legende(("#22201d", T("prix de clôture", "closing price"), True), ("rgba(154,85,40,.40)", "50 %" if L.LANG == "fr" else "50%", False),
                     ("rgba(154,85,40,.24)", "80 %" if L.LANG == "fr" else "80%", False), ("rgba(154,85,40,.13)", "95 %" if L.LANG == "fr" else "95%", False),
                     ("#9a5528", T("trajectoire centrale de référence (prix inchangé)", "central reference path (unchanged price)"), True)),
             source(T("$/t. Source : Yahoo Finance (CC=F), calculs du site. Les bandes relient le point de départ aux intervalles calculés aux seuls horizons évalués (1, 5 et 20 séances) : entre deux horizons, le tracé est une simple liaison, et rien n'est prolongé au-delà de 20 séances. Survoler un horizon affiche ses quantiles.",
                      "$/t. Source: Yahoo Finance (CC=F), site computations. The bands join the starting point to the intervals computed at the evaluated horizons only (1, 5 and 20 sessions): between two horizons the drawing is a simple link, and nothing is extended beyond 20 sessions. Hover over a horizon to see its quantiles.")))


def prev_distributions():
    s1, s5 = T("séance", "session"), T("séances", "sessions")
    return H(graphique("v3-distributions", T("Densité du prix à l'échéance, selon l'horizon", "Density of the price at the horizon, by horizon")),
             legende(("#c69a78", "1 " + s1, False), ("#9a5528", "5 " + s5, False), ("#2f6690", "20 " + s5, False)),
             source(T("Probabilité de dépassement : probabilité que le prix de clôture à l'échéance soit au-dessus de chaque niveau. Densité : estimée à partir des 199 quantiles prévus, lissée. Petits traits en bas : quantiles 10 %, 50 % et 90 %. Survoler le graphique donne, pour chaque horizon, la probabilité de finir au-dessus ou en dessous du prix pointé. La dispersion s'élargit avec l'horizon, à peu près comme la racine du nombre de séances.",
                      "Exceedance probability: probability that the closing price at the horizon is above each level. Density: estimated from the 199 forecast quantiles, smoothed. Short ticks at the bottom: 10%, 50% and 90% quantiles. Hovering shows, for each horizon, the probability of ending above or below the price pointed at. The spread widens with the horizon, roughly as the square root of the number of sessions.")),
             tableau_previsions(), tableau_extremes())


def tableau_previsions():
    p, h = P(), P()["horizons"]
    fr = L.LANG == "fr"
    lignes = []
    for k in ("1", "5", "20"):
        q = h[k]["prix_quantiles"]
        lignes.append([f"{k}&nbsp;{T('séance', 'session')}{'s' if k != '1' else ''}", date_courte(h[k]["echeance_estimee"]), nf(p["prix_reference"])] +
                      [nf(q[x]) for x in ("0.025", "0.100", "0.250", "0.500", "0.750", "0.900", "0.975")] +
                      [f"{nf(q['0.100'])} – {nf(q['0.900'])}", f"{nf(q['0.025'])} – {nf(q['0.975'])}", pc(h[k]["vol_annualisee"], 0)])
    qs = [("q 2,5 %" if fr else "q 2.5%"), ("q 10 %" if fr else "q 10%"), ("q 25 %" if fr else "q 25%"), ("q 50 %" if fr else "q 50%"),
          ("q 75 %" if fr else "q 75%"), ("q 90 %" if fr else "q 90%"), ("q 97,5 %" if fr else "q 97.5%")]
    t = tableau([T("Horizon", "Horizon"), T("Échéance estimée", "Estimated date"), T("Prix central", "Central price"), *qs,
                 T("Intervalle 80 %", "80% interval"), T("Intervalle 95 %", "95% interval"), T("Volatilité annualisée", "Annualised volatility")],
                lignes, num=set(range(2, 13)), legende=T("Tableau des prévisions ($/t)", "Forecast table ($/t)"))
    return t + source(T("Quantiles du prix à la clôture de l'échéance. Prix central : prix de référence, faute de dérive démontrée ; la médiane prévue en diffère de quelques dollars à cause de l'asymétrie des résidus. L'échéance réelle est la n-ième séance de cotation ; la date affichée l'estime avec le calendrier des jours fériés américains.",
                        "Quantiles of the closing price at the horizon. Central price: reference price, as no drift is demonstrated; the forecast median differs by a few dollars because of residual skewness. The actual horizon is the n-th trading session; the date shown estimates it with the US holiday calendar."))


def tableau_extremes():
    h = P()["horizons"]
    lignes = []
    for k in ("0.03", "0.05", "0.1"):
        s = pc(float(k), 0)
        lignes.append([T(f"Hausse de plus de {s} à l'échéance", f"Rise of more than {s} at the horizon")] + [pc(h[x]["p_terminal"][k]["hausse"]) for x in ("1", "5", "20")])
        lignes.append([T(f"Baisse de plus de {s} à l'échéance", f"Fall of more than {s} at the horizon")] + [pc(h[x]["p_terminal"][k]["baisse"]) for x in ("1", "5", "20")])
        # la probabilite de toucher est au moins celle de finir au-dela (queues de la simulation plus fines que celles du moteur)
        lignes.append([T(f"±{s} touché en cours de période (expérimental)", f"±{s} touched during the period (experimental)")] +
                      [pc(max(h[x]["p_franchissement"][k]["l_un_ou_l_autre"], h[x]["p_terminal"][k]["absolu"])) for x in ("1", "5", "20")])
    return (tableau([T("Événement", "Event"), "1 " + T("séance", "session"), "5 " + T("séances", "sessions"), "20 " + T("séances", "sessions")], lignes, num={1, 2, 3},
                    legende=T("Probabilités de mouvements extrêmes", "Probabilities of extreme moves")) +
            source(T("Les probabilités de hausse et de baisse sont presque symétriques : le moteur ne contient aucune information de direction. Sur 2012-2026, les probabilités de variation absolue du moteur ne battent pas une simple EWMA de façon significative (tests P4 et P5 non retenus).",
                     "The probabilities of rises and falls are almost symmetric: the engine contains no directional information. Over 2012-2026, the engine's absolute-move probabilities do not significantly beat a simple EWMA (tests P4 and P5 not retained).")))


def prev_volatilite():
    p = P()
    h20, p7, R = p["horizons"]["20"], D()["p7"], resume_p7()
    s = R["s"]
    lignes = [[T("Moteur HAR (retenu)", "HAR engine (retained)"), nf(s["negociable/moteur"]["brier"], 4), "–", nf(s["public/moteur"]["brier"], 4)],
              [T("Fréquence des 3 dernières années (benchmark le plus dur)", "Frequency over the last 3 years (hardest benchmark)"), nf(R["freq3"], 4), pc(R["gain_f3"], 0, True), nf(s["public/freq_3ans"]["brier"], 4)],
              [T("Fréquence sur tout l'historique d'entraînement", "Frequency over the whole training history"), nf(R["freq_tr"], 4), pc(R["gain_tr"], 0, True), nf(s["public/freq_entrainement"]["brier"], 4)],
              [T("Persistance (régression logistique sur la volatilité des 20 dernières séances)", "Persistence (logistic regression on the last 20 sessions' volatility)"), nf(R["pers"], 4), pc(R["gain_pers"], 0, True), nf(s["public/persistance_A2"]["brier"], 4)]]
    per = [[T("2012-2026 (ensemble)", "2012-2026 (all)"), pc(p7["gain"], 0, True)], ["2012-2021", pc(p7["gain_2012_2021"], 0, True)],
           ["2022-2026", pc(p7["gain_2022_2026"], 0, True)], [T("sans 2024-2025", "without 2024-2025"), pc(p7["gain_sans_2024_2025"], 0, True)],
           [T("série publique CC=F", "public series CC=F"), pc(R["pub_f3"], 0, True)]]
    return H(
        '<div class="v3-tuiles">',
        tuile(T("Probabilité estimée", "Estimated probability"), pc(h20["p_volatilite_haute"], 0), T(f"calcul du {date_longue(p['genere_le_utc'][:10])}", f"computed on {date_longue(p['genere_le_utc'][:10])}"), True),
        tuile(T("Horizon", "Horizon"), T("20 séances", "20 sessions"), T("environ un mois de cotation", "about one month of trading")),
        tuile(T("Seuil de forte volatilité", "High-volatility threshold"), pc(h20["seuil_volatilite_haute_annualisee"], 0), T("volatilité annualisée réalisée sur 20 séances", "annualised realised volatility over 20 sessions")),
        tuile(T("Fréquence historique", "Historical frequency"), pc(h20["frequence_historique_volatilite_haute"], 0), T("part des périodes de 20 séances au-dessus du seuil, 2005-2026", "share of 20-session periods above the threshold, 2005-2026")),
        "</div>",
        "<p><b>" + T("Définition.", "Definition.") + "</b> " + T("Un épisode de forte volatilité est une période de 20 séances dont la volatilité réalisée (écart-type annualisé des rendements quotidiens de clôture) dépasse le 80e centile de toutes les périodes de 20 séances connues à la date du calcul. Le seuil est donc fixé à partir du passé seul ; par construction, environ une période sur cinq le dépasse.",
                                                           "A high-volatility episode is a 20-session period whose realised volatility (annualised standard deviation of daily close-to-close returns) exceeds the 80th percentile of all 20-session periods known at the date of computation. The threshold is thus set from past data only; by construction, about one period in five exceeds it.") + "</p>",
        "<p>" + T(f"C'est le seul des 14 tests principaux du Risk Engine retenu après correction de Holm (p corrigée {pv(p7['p_holm'])}). Sur la série négociable de New York, 2012-2026, le score de Brier du moteur ({nf(R['brier'], 3)}) est inférieur de {pc(R['gain_f3'], 0)} à celui de la fréquence des trois dernières années, le benchmark le plus difficile parmi ceux fixés à l'avance, et de {pc(R['gain_pers'], 0)} à celui d'une règle de persistance ajoutée ensuite par prudence.",
                  f"It is the only one of the Risk Engine's 14 main tests retained after Holm correction (corrected p {pv(p7['p_holm'])}). On the New York tradable series, 2012-2026, the engine's Brier score ({nf(R['brier'], 3)}) is {pc(R['gain_f3'], 0)} lower than that of the frequency over the last three years, the hardest of the pre-specified benchmarks, and {pc(R['gain_pers'], 0)} lower than that of a persistence rule added later as a precaution.") + "</p>",
        bandeau(T("Ces pourcentages mesurent une baisse de l'erreur quadratique des probabilités (score de Brier), pas un taux de réussite, et encore moins un taux de réussite sur le sens du prix. Ils confirment surtout un fait connu : la volatilité persiste et se regroupe dans le temps.",
                  "These percentages measure a reduction in the squared error of the probabilities (Brier score), not a success rate, let alone a success rate on the direction of the price. They mainly confirm a known fact: volatility persists and clusters in time."), classe=""),
        graphique("v3-p7-historique", T("Probabilité estimée hors échantillon, CC=F, 2012-2026 (une valeur par semaine)", "Out-of-sample estimated probability, CC=F, 2012-2026 (one value per week)")),
        legende(("#9a5528", T("moteur HAR", "HAR engine"), True), ("#2f6690", T("persistance", "persistence"), True), ("#5f5a52", T("fréquence des 3 dernières années", "frequency over the last 3 years"), True),
                ("#ece5da", T("épisode effectivement observé dans les 20 séances suivantes", "episode actually observed in the following 20 sessions"), False)),
        source(T("Chaque point est calculé avec un modèle estimé sur les seules années antérieures (validation chronologique annuelle). Données publiques Yahoo CC=F ; le test principal porte sur la série négociable de New York (données Bloomberg sous licence), dont seuls les résultats agrégés sont publiés.",
                 "Each point is computed with a model estimated on earlier years only (yearly chronological validation). Public Yahoo CC=F data; the main test uses the New York tradable series (licensed Bloomberg data), of which only aggregated results are published.")),
        '<div class="columns"><div class="column" style="flex:1 1 48%">',
        graphique("v3-p7-calibration", T("Calibration : probabilité prévue et fréquence observée", "Calibration: forecast probability and observed frequency")),
        legende(("#9a5528", T("série négociable", "tradable series"), False), ("#2f6690", "CC=F", False)),
        source(T("Déciles de probabilité prévue, 2012-2026. Sur la diagonale, une probabilité de 30 % correspond à 30 % d'épisodes observés.", "Deciles of forecast probability, 2012-2026. On the diagonal, a 30% probability corresponds to 30% observed episodes.")),
        '</div><div class="column" style="flex:1 1 48%">',
        tableau([T("Méthode", "Method"), T("Brier, série négociable", "Brier, tradable series"), T("Gain du moteur", "Engine gain"), T("Brier, CC=F", "Brier, CC=F")], lignes, num={1, 2, 3}, legende=T("Score de Brier (plus bas = meilleur)", "Brier score (lower = better)")),
        tableau([T("Période", "Period"), T("Gain face à la fréquence 3 ans", "Gain against the 3-year frequency")], per, num={1}, legende=T("Gain par période", "Gain by period")),
        "</div></div>")


def prev_calculateur_intro():
    t10, a10 = frequences_10()
    return H("<p>" + T(f"La seconde probabilité est toujours au moins égale à la première. Sur 2012-2026 (série négociable de New York, 20 séances), un mouvement de ±10 % a été atteint en cours de période dans {pc(t10, 0)} des cas, contre {pc(a10, 0)} à l'échéance : environ deux fois plus souvent.",
                       f"The second probability is always at least the first. Over 2012-2026 (New York tradable series, 20 sessions), a ±10% move was reached during the period in {pc(t10, 0)} of cases, against {pc(a10, 0)} at the horizon: about twice as often.") + "</p>",
             '<div id="v3-calculateur"></div>')


def prev_modeles():
    sc = [r for r in D()["moteur"]["scores"] if r["serie"] == "negociable"]
    noms = {"fhs": T("HAR, résidus historiques filtrés (moteur)", "HAR, filtered historical residuals (engine)"), "normale": T("HAR, loi normale", "HAR, normal"),
            "student": T("HAR, loi de Student", "HAR, Student t"), "historique": T("Distribution historique fixe (3 ans)", "Fixed historical distribution (3 years)"),
            "ewma": T("EWMA, loi normale", "EWMA, normal"), "garch": "GARCH(1,1), Student"}
    lignes = []
    for r in sorted(sc, key=lambda r: (r["horizon"], list(noms).index(r["methode"]))):
        g = r["gain_vs_benchmark_dur"]
        lignes.append([str(r["horizon"]), noms[r["methode"]], nf(r["crps"], 5), (pc(g, 1, True), "c-pos" if g > .01 else "c-neg" if g < -.01 else ""),
                       pc(r["couverture_50"], 0), pc(r["couverture_80"], 0), pc(r["couverture_95"], 0), (pc(r["couverture95_2022_2026"], 0), "c-neg" if r["couverture95_2022_2026"] < .92 else "")])
    ku = [r for r in D()["moteur"]["kupiec"] if r["serie"] == "negociable" and r["queue"] in (1, 99)]
    K = [[noms[r["methode"]], T("queue basse 1 %", "lower 1% tail") if r["queue"] == 1 else T("queue haute 1 %", "upper 1% tail"), pc(r["observe"], 2), pv(r["p_kupiec"])] for r in ku]
    items = [{"n": noms[r["methode"]], "v": r["couverture95_2022_2026"] - .95, "c": "#9a5528" if r["methode"] == "fhs" else "#c69a78",
              "info": f"{noms[r['methode']]}<br>2012-2026 : {pc(r['couverture_95'])}<br>2022-2026 : {pc(r['couverture95_2022_2026'])}"} for r in sc if r["horizon"] == 20]
    return H(
        tableau([T("Horizon", "Horizon"), T("Méthode", "Method"), "CRPS", T("Gain face au benchmark le plus dur", "Gain against the hardest benchmark"), T("Couv. 50 %", "Cov. 50%"), T("Couv. 80 %", "Cov. 80%"),
                 T("Couv. 95 %", "Cov. 95%"), T("Couv. 95 %, 2022-2026", "Cov. 95%, 2022-2026")], lignes, num={2, 3, 4, 5, 6, 7},
                legende=T("Série négociable de New York, rendements logarithmiques, 2012-2026", "New York tradable series, log returns, 2012-2026")),
        source(T("Benchmark le plus dur : le meilleur, à chaque horizon, parmi la distribution historique, l'EWMA et le GARCH. Bleu : gain supérieur à 1 % ; brun : perte de plus de 1 % ou couverture à 95 % inférieure à 92 %. La largeur moyenne des intervalles n'a pas été conservée par le Risk Engine et n'est donc pas affichée. Source : cacao-risk-engine, m1_scores.",
                 "Hardest benchmark: the best, at each horizon, among the historical distribution, EWMA and GARCH. Blue: gain above 1%; brown: loss of more than 1% or 95% coverage below 92%. The average interval width was not stored by the Risk Engine and is therefore not shown. Source: cacao-risk-engine, m1_scores.")),
        '<p class="titre-fig">' + T("Couverture de l'intervalle à 95 % pendant la crise de 2022-2026 (20 séances)", "Coverage of the 95% interval during the 2022-2026 crisis (20 sessions)") + "</p>",
        f'<div class="v3-graph" data-v3-barres="{barres_attr(items, marge=270, min=-.12, max=.01, titre="couverture")}"></div>',
        source(T("Écart à la couverture nominale de 95 %. Tous les modèles ont été pris de court par la crise : leurs intervalles étaient trop étroits face à l'envolée de 2024.", "Gap to the nominal 95% coverage. All models were caught out by the crisis: their intervals were too narrow for the 2024 surge.")),
        tableau([T("Méthode", "Method"), T("Queue", "Tail"), T("Fréquence observée", "Observed frequency"), T("p de Kupiec", "Kupiec p")], K, num={2, 3},
                legende=T("Queues à 1 % à 1 séance (test de Kupiec : p faible = queue mal calibrée)", "1% tails at 1 session (Kupiec test: low p = badly calibrated tail)")))


# =========================================================================== Laboratoire
PROGRAMMES = ["Projet principal", "Cacao Lab", "Cacao Fundamentals", "Advanced Forecasting", "Risk Engine"]


def nom_programme(p):
    return {"Projet principal": T("Projet principal — économétrie et déterminants du prix", "Main project — econometrics and price drivers"),
            "Cacao Lab": T("Cacao Lab — compétition de modèles", "Cacao Lab — model competition"),
            "Cacao Fundamentals": T("Cacao Fundamentals — fondamentaux", "Cacao Fundamentals — fundamentals"),
            "Advanced Forecasting": T("Advanced Forecasting — données nouvelles et méthodes avancées", "Advanced Forecasting — new data and advanced methods"),
            "Risk Engine": T("Risk Engine — prévisions probabilistes et risques", "Risk Engine — probabilistic forecasts and risk")}[p]


@lru_cache(None)
def n_modeles():
    noms = set()
    for f, col in (("projet_phase2_comparaisons.csv", "configuration"), ("projet_lasso_decisions.csv", "modele"), ("projet_v2_phase2_decisions.csv", "modele"),
                   ("projet_v2_phase3_decisions.csv", "modele"), ("projet_v2_phase6_decisions.csv", "modele"), ("projet_v2_phase5_decisions.csv", "modele"),
                   ("projet_pt15_inference.csv", "strategie"), ("lab_decisions.csv", "modele"), ("fond_decisions.csv", "modele")):
        noms |= {f"{f.split('_')[0]}:{x}" for x in lab(f)[col].unique()}
    noms |= {f"avance:{h}" for h in lab("avance_decisions.csv").hypothese.unique()}
    noms |= {"risk:har_fhs", "risk:har_normale", "risk:har_student"}
    return len(noms)


def labo_chiffres(tuiles=True, detail=True):
    C = D()["chiffres"]
    inv = [r for r in D()["inventaire"] if r["statut"] != "non realisable"]
    lp = []
    for p in PROGRAMMES:
        r = [x for x in inv if x["programme"] == p]
        lp.append([nom_programme(p), str(len(r)), str(sum(x["statut"] == "retenu" for x in r)), str(sum(x["statut"] in ("non robuste", "remplace") for x in r)), str(sum(x["statut"] == "negatif" for x in r))])
    lp.append([f"<b>{T('Total', 'Total')}</b>", f"<b>{C['tests']}</b>", f"<b>{C['retenus']}</b>", f"<b>{C['non_robustes'] + C['remplaces']}</b>", f"<b>{C['negatifs']}</b>"])
    t = H(
        '<div class="v3-tuiles">',
        tuile(T("Programmes de recherche", "Research programmes"), str(len(PROGRAMMES)), T("projet principal et quatre laboratoires", "main project and four labs")),
        tuile(T("Tests de décision", "Decision tests"), nf(C["tests"]), T(f"plus {C['replications_negociables_cacao_lab']} réplications sur la série négociable, non comptées", f"plus {C['replications_negociables_cacao_lab']} replications on the tradable series, not counted"), True),
        tuile(T("Hypothèses retenues", "Hypotheses retained"), str(C["retenus"]), T("selon la règle fixée avant chaque calcul", "under the rule set before each computation"), True),
        tuile(T("Non retenues", "Not retained"), nf(C["negatifs"] + C["non_robustes"] + C["remplaces"]), T(f"dont {C['non_robustes']} non robustes et {C['remplaces']} remplacée", f"of which {C['non_robustes']} not robust and {C['remplaces']} superseded")),
        tuile(T("Spécifications de modèles", "Model specifications"), str(n_modeles()), T("noms distincts dans les fichiers de décision", "distinct names in the decision files")),
        tuile(T("Périodes", "Periods"), "2005-2026", T("tests hors échantillon 2010/2012-2026 ; examen final 2022-2026", "out-of-sample tests 2010/2012-2026; final exam 2022-2026")),
        tuile(T("Horizons évalués", "Horizons evaluated"), "1 → 120", T("séances (1, 5, 20, 60, 120), et 3, 6, 12 mois", "sessions (1, 5, 20, 60, 120), and 3, 6, 12 months")),
        tuile(T("Familles de données", "Data families"), "10", T("prix, courbe, marchés liés, change, météo, satellite, fondamentaux ICCO/ICE/FAOSTAT, broyages, options, géopolitique", "prices, curve, related markets, FX, weather, satellite, ICCO/ICE/FAOSTAT fundamentals, grindings, options, geopolitics")),
        "</div>")
    d = H(
        bandeau(T(f"Ces {C['tests']} tests ne sont pas des expériences indépendantes : ils réutilisent la même histoire des prix (2005-2026), souvent les mêmes années de test, et beaucoup comparent des variantes proches. C'est pourquoi chaque programme applique une correction pour tests multiples (Holm ou FDR) et pourquoi le seul juge vraiment indépendant sera le suivi prospectif. Ce total corrige un décompte antérieur de 417, qui omettait le LASSO et les phases 2, 3, 4 et 6 de la V2.",
                  f"These {C['tests']} tests are not independent experiments: they reuse the same price history (2005-2026), often the same test years, and many compare close variants. That is why each programme applies a multiple-testing correction (Holm or FDR), and why the only truly independent judge will be live tracking. This total corrects an earlier count of 417, which left out the LASSO and V2 phases 2, 3, 4 and 6."), classe=""),
        tableau([T("Programme", "Programme"), T("Tests", "Tests"), T("Retenus", "Retained"), T("Non robustes ou remplacés", "Not robust or superseded"), T("Négatifs", "Negative")], lp, num={1, 2, 3, 4}))
    return H(*([t.data] if tuiles else []), *([d.data] if detail else []))


def labo_explorer():
    return H('<div id="v3-lab-filtres" class="v3-controles"></div><div id="v3-lab-compte" class="compte"></div><div id="v3-lab-table" class="table-large"></div><div id="v3-lab-pages" class="v3-pagination"></div>')


def labo_heat(cible):
    return H(f'<div id="v3-lab-heat-{cible}" class="table-large"></div>')


def labo_direction():
    la = lab("projet_lasso_decisions.csv").query("cible == 'sens'")
    h5 = lab("avance_decisions.csv").query("hypothese == 'H5'")
    dl = [[T("Projet principal", "Main project"), "Logistic LASSO", str(int(r.horizon)), T("benchmark le plus dur", "hardest benchmark"), pc(r.gain_final, 1, True), pv(r.p_holm)] for r in la.itertuples()]
    dl += [["Advanced Forecasting", T("classifieur sélectif (logit)", "selective classifier (logit)"), str(int(r.horizon)), T("marche aléatoire", "random walk"), pc(r.gain, 1, True), pv(r.p_holm)] for r in h5.itertuples()]
    return H(tableau([T("Programme", "Programme"), T("Modèle", "Model"), "h", T("Benchmark", "Benchmark"), T("Gain", "Gain"), T("p corrigée", "corrected p")], dl, num={2, 4, 5}),
             source(T("Score de Brier pour le sens (hausse ou baisse). Aucun gain significatif : le sens du prix n'est pas prévisible avec ces données.", "Brier score for the sign (up or down). No significant gain: the direction of the price is not forecastable with these data.")))


def labo_distribution():
    m1 = lab("risk_m1_scores.csv").query("serie == 'negociable'")
    noms = {"fhs": T("HAR, résidus filtrés", "HAR, filtered residuals"), "normale": T("HAR, normale", "HAR, normal"), "student": T("HAR, Student", "HAR, Student t"),
            "historique": T("historique 3 ans", "3-year historical"), "ewma": "EWMA", "garch": "GARCH-t"}
    piv = m1.pivot(index="methode", columns="horizon", values="crps")
    best = piv.min()
    dl = [[noms[m]] + [(nf(piv.loc[m, h], 5), "c-pos" if piv.loc[m, h] == best[h] else "c-neg2" if piv.loc[m, h] > best[h] * 1.02 else "") for h in (1, 5, 20)] for m in noms]
    return H(tableau([T("Méthode", "Method"), "CRPS h=1", "CRPS h=5", "CRPS h=20"], dl, num={1, 2, 3}),
             source(T("Série négociable, 2012-2026. Bleu : meilleur CRPS de la colonne ; brun : plus de 2 % au-dessus. Les cinq méthodes à volatilité conditionnelle (trois variantes du HAR, EWMA, GARCH) sont à moins de 0,3 % les unes des autres.",
                      "Tradable series, 2012-2026. Blue: best CRPS in the column; brown: more than 2% above. The five conditional-volatility methods (three HAR variants, EWMA, GARCH) are within 0.3% of each other.")))


def labo_extremes():
    m2 = lab("risk_m2_scores.csv").query("serie == 'negociable'")
    ev = {"abs5_0.05": (T("|variation| > 5 % en 5 séances (P4)", "|move| > 5% in 5 sessions (P4)"), "P4"), "abs20_0.1": (T("|variation| > 10 % en 20 séances (P5)", "|move| > 10% in 20 sessions (P5)"), "P5"),
          "touche20_0.05": (T("±5 % touché en 20 séances (P6)", "±5% touched in 20 sessions (P6)"), "P6"), "volhaute20": (T("forte volatilité à 20 séances (P7)", "high volatility at 20 sessions (P7)"), "P7")}
    xl = []
    for k, (n, t) in ev.items():
        x = m2[m2.evenement == k].set_index("methode")
        b = x.loc["moteur", "benchmark_dur"]
        xl.append([n, nf(x.loc["moteur", "brier"], 4), b.replace("_", " ").replace("freq 3ans", T("fréquence 3 ans", "3-year frequency")).replace("ewma normale", "EWMA"),
                   nf(x.loc[b, "brier"], 4), (pc(x.loc["moteur", "skill_vs_dur"], 1, True), "c-pos2" if k == "volhaute20" else ""), pv(holm().get(t))])
    return H(tableau([T("Événement", "Event"), T("Brier moteur", "Engine Brier"), T("Benchmark le plus dur", "Hardest benchmark"), T("Brier benchmark", "Benchmark Brier"), T("Gain", "Gain"), T("p corrigée", "corrected p")], xl, num={1, 3, 4, 5}),
             source(T("Série négociable, 2012-2026. Seul l'épisode de forte volatilité est retenu.", "Tradable series, 2012-2026. Only the high-volatility episode is retained.")))


def labo_raisons():
    raisons = [[T("Absence de preuve de prévisibilité", "Absence of evidence of predictability"), T("le test ne peut ni confirmer ni exclure un effet", "the test can neither confirm nor rule out an effect"), T("fondamentaux à 60-120 séances, révisions ICCO (p corrigée 0,055)", "fundamentals at 60-120 sessions, ICCO revisions (corrected p 0.055)")],
               [T("Preuve d'absence d'un effet suffisamment important", "Evidence of absence of a large enough effect"), T("beaucoup de données, intervalles étroits autour de zéro", "plenty of data, narrow intervals around zero"), T("rendements à 1 et 5 séances : 18 modèles, des milliers de prévisions", "returns at 1 and 5 sessions: 18 models, thousands of forecasts")],
               [T("Insuffisance des données", "Insufficient data"), T("la donnée utile n'existe pas ou n'est pas datée", "the useful data do not exist or are not dated"), T("arrivées aux ports, consensus d'analystes, premières publications ECA", "port arrivals, analyst consensus, first ECA releases")],
               [T("Faible puissance statistique", "Low statistical power"), T("trop peu de périodes indépendantes", "too few independent periods"), T("12 mois depuis 2022 : moins de 5 fenêtres indépendantes ; 47 révisions ICCO ; 38 trimestres ECA", "12 months since 2022: fewer than 5 independent windows; 47 ICCO revisions; 38 ECA quarters")],
               [T("Instabilité des relations", "Unstable relations"), T("un effet présent sur une période disparaît sur une autre", "an effect present in one period disappears in another"), T("modèles de volatilité utiles en 2023-2025 et nuisibles en 2020-2021 ; ECA avant et après 2021", "volatility models useful in 2023-2025 and harmful in 2020-2021; ECA before and after 2021")],
               [T("Artefacts méthodologiques", "Methodological artefacts"), T("le résultat vient de la construction des données ou du benchmark", "the result comes from how the data or benchmark were built"), T("écart Londres-New York et changements d'échéance ; gain du HAR face à un benchmark historique trop faible ; simulation des franchissements avant correction", "London-New York spread and contract rolls; HAR gain against a too-weak historical benchmark; crossing simulation before correction")]]
    return H(tableau([T("Raison", "Reason"), T("Ce que cela veut dire", "What it means"), T("Exemples", "Examples")], raisons))


# =========================================================================== Suivi prospectif
def suivi_registre():
    return H('<div id="v3-suivi-registre" class="table-large"></div>')


def suivi_audit():
    A = pd.read_csv(SORTIE / "audit_registres.csv")
    lignes = [[r.registre, str(r.reference_min) + (f" → {r.reference_max}" if r.reference_max != r.reference_min else ""), str(r.emission).replace("T", " ").replace("Z", " UTC"),
               str(int(r.previsions)), str(int(r.evaluees)), statut_badge(r.statut)] for r in A.itertuples()]
    return H(tableau([T("Registre", "Register"), T("Date du prix de référence", "Reference price date"), T("Émission", "Issued"), T("Prévisions", "Forecasts"),
                      T("Évaluées", "Evaluated"), T("Statut", "Status")], lignes, num={3, 4}),
             source(T("Émission : champ d'horodatage du registre ou, à défaut (cacao-lab), date de dernière écriture du fichier, qui en est une borne supérieure. Horizon entamé : émise après l'ouverture de la première séance, avant l'échéance ; rétrospective : émise après l'échéance.",
                      "Issued: the register's timestamp field or, failing that (cacao-lab), the file's last-write time, which is an upper bound. Horizon already started: issued after the first session opened, before the horizon date; retrospective: issued after the horizon date.")))


def suivi_performances():
    return H('<div id="v3-suivi-perf"></div>')


# =========================================================================== Anticipations du marche
def antic_icco_resume():
    I, hol = D()["icco"], holm()
    dec = {r["test"]: r for r in I["decisions"]}
    he = I["hors_echantillon"]
    obs = np.array([r["obs"] for r in he]); pre = np.array([r["prevision"] for r in he])
    rm = lambda x: float(np.sqrt(np.mean((obs - x) ** 2)))  # noqa: E731
    lignes = [[T("Production", "Production"), "−", nf(dec["P8"]["modele"], 2), pv(dec["P8"]["p"]), pv(hol["P8"])],
              [T("Broyages", "Grindings"), "+", nf(dec["P9"]["modele"], 2), pv(dec["P9"]["p"]), pv(hol["P9"])],
              [T("Stocks", "Stocks"), "−", nf(dec["P10"]["modele"], 2), pv(dec["P10"]["p"]), pv(hol["P10"])],
              [T("Solde (excédent ou déficit)", "Balance (surplus or deficit)"), "−", nf(dec["P11"]["modele"], 3), pv(dec["P11"]["p"]), pv(hol["P11"])]]
    return H('<div class="v3-tuiles">',
             tuile(T("Corrélation de rang (solde)", "Rank correlation (balance)"), nf(dec["P11"]["modele"], 3), T("série négociable de New York", "New York tradable series"), True),
             tuile(T("Révisions", "Revisions"), str(dec["P11"]["n"]), "2007-2026"),
             tuile(T("p corrigée (Holm, 14 tests)", "Corrected p (Holm, 14 tests)"), pv(hol["P11"]), T("seuil : 0,05", "threshold: 0.05")),
             tuile(T("Gain de prévision hors échantillon", "Out-of-sample forecasting gain"), T("aucun", "none"), T(f"erreur {nf(rm(pre), 2)} contre {nf(rm(0 * obs), 2)} pour « révision nulle »", f"error {nf(rm(pre), 2)} vs {nf(rm(0 * obs), 2)} for \"zero revision\"")),
             "</div>",
             tableau([T("Révision de…", "Revision of…"), T("Signe attendu", "Expected sign"), "ρ", "p", T("p corrigée", "corrected p")], lignes, num={2, 3, 4},
                     legende=T("Rendement entre deux éditions et révision suivante (47 révisions)", "Return between two editions and next revision (47 revisions)")))


def antic_icco_details():
    I = D()["icco"]
    ds = [r for r in I["descriptif"] if r["revision"] == "solde"]
    loyo = [r["rho"] for r in ds if r["variante"].startswith("sans 20") and len(r["variante"]) == 9]
    var = {r["variante"]: r["rho"] for r in ds}
    he = I["hors_echantillon"]
    obs = np.array([r["obs"] for r in he]); pre = np.array([r["prevision"] for r in he]); moy = np.array([r["moyenne"] for r in he])
    rm = lambda x: float(np.sqrt(np.mean((obs - x) ** 2)))  # noqa: E731
    sens = float(np.mean(np.sign(pre) == np.sign(obs)))
    return H(
        "<ul><li>" + T(f"Le signe est stable : en retirant une année à la fois, ρ reste entre {nf(min(loyo), 2)} et {nf(max(loyo), 2)}. Il vaut {nf(var['2007_2016'], 2)} sur 2007-2016 et {nf(var['2017_2026'], 2)} sur 2017-2026 ; sans les années 2023-2026, {nf(var['sans_2023_2026'], 2)}.",
                       f"The sign is stable: removing one year at a time, ρ stays between {nf(min(loyo), 2)} and {nf(max(loyo), 2)}. It is {nf(var['2007_2016'], 2)} over 2007-2016 and {nf(var['2017_2026'], 2)} over 2017-2026; without 2023-2026, {nf(var['sans_2023_2026'], 2)}.") + "</li>",
        "<li>" + T(f"L'information est dans le rendement de toute la période entre deux éditions, pas dans celui des 20 dernières séances (ρ = {nf(var['rend_20'], 2)}) : le prix suit l'information au fil de l'eau, il n'anticipe pas la date de publication.",
                   f"The information is in the return over the whole period between two editions, not over the last 20 sessions (ρ = {nf(var['rend_20'], 2)}): the price follows the information as it arrives; it does not anticipate the release date.") + "</li>",
        "<li>" + T(f"Hors échantillon, une régression sur le rendement prévoit moins bien la révision suivante que « révision nulle » (erreur {nf(rm(pre), 2)} contre {nf(rm(0 * obs), 2)}, et {nf(rm(moy), 2)} pour la moyenne passée) ; le signe n'est juste que dans {pc(sens, 0)} des cas.",
                   f"Out of sample, a regression on the return forecasts the next revision less well than \"zero revision\" (error {nf(rm(pre), 2)} vs {nf(rm(0 * obs), 2)}, and {nf(rm(moy), 2)} for the past mean); the sign is right in only {pc(sens, 0)} of cases.") + "</li></ul>")


def antic_icco_graphique():
    I = D()["icco"]
    dec = {r["test"]: r for r in I["decisions"]}
    opts = "".join(f'<option value="{v}">{t}</option>' for v, t in (("rev_solde", T("solde", "balance")), ("rev_production", T("production", "production")),
                                                                   ("rev_stocks", T("stocks", "stocks")), ("rev_broyages", T("broyages", "grindings"))))
    return H('<p class="titre-fig">' + T("Rendement de CC=F entre deux éditions et révision suivante", "CC=F return between two editions and next revision") + "</p>",
             f'<div class="v3-controles"><label for="v3-icco-choix">{T("Révision", "Revision")}</label><select id="v3-icco-choix">{opts}</select></div>',
             '<div class="v3-graph" id="v3-icco-nuage" style="max-width:620px"></div>',
             source(T(f"Révision en points de pourcentage des broyages de la campagne. Le graphique utilise les prix publics CC=F ; sur ces prix, la corrélation du solde est plus faible (ρ = {nf(I['rho_cc_f'], 2)}, n = {I['n_cc_f']}) que sur la série négociable ({nf(dec["P11"]["modele"], 2)}), en partie à cause des sauts lors des changements d'échéance. Sources : bulletins trimestriels de l'ICCO, Yahoo Finance.",
                      f"Revision in percentage points of the season's grindings. The chart uses public CC=F prices; on these prices the balance correlation is weaker (ρ = {nf(I['rho_cc_f'], 2)}, n = {I['n_cc_f']}) than on the tradable series ({nf(dec["P11"]["modele"], 2)}), partly because of jumps at contract rolls. Sources: ICCO quarterly bulletins, Yahoo Finance.")))


def _eca():
    return ({r["controle"]: r["rho"] for r in D()["eca"]["robustesse"] if r["serie"] == "negociable"}, D()["eca"]["decision"][0]["p"])


def antic_eca_intro():
    eca, p = _eca()
    return H("<p>" + T(f"L'association européenne du cacao (ECA) publie chaque trimestre les broyages de ses membres. Un premier calcul exploratoire du laboratoire avancé reliait la « surprise » de broyages au rendement des 20 séances suivantes (ρ = +0,33, sur CC=F). Le test fixé ensuite dans le Risk Engine, sur la série négociable, donne ρ = {nf(eca['reference'], 2)} (p = {pv(p)}) : non retenu.",
                       f"The European Cocoa Association (ECA) publishes its members' grindings every quarter. A first exploratory computation in the advanced lab linked the grinding \"surprise\" to the return over the next 20 sessions (ρ = +0.33, on CC=F). The test then pre-specified in the Risk Engine, on the tradable series, gives ρ = {nf(eca['reference'], 2)} (p = {pv(p)}): not retained.") + "</p>")


def antic_eca_details():
    eca, _ = _eca()
    noms = {"reference": T("référence (protocole)", "reference (protocol)"), "2016-2020": "2016-2020", "2021-2026": "2021-2026", "sans 2024-2025": T("sans 2024-2025", "without 2024-2025"),
            "sans les 3 plus grandes surprises": T("sans les 3 plus grandes surprises", "without the 3 largest surprises"), "retrait d'un evenement : minimum": T("retrait d'un trimestre : minimum", "one quarter removed: minimum"),
            "retrait d'un evenement : maximum": T("retrait d'un trimestre : maximum", "one quarter removed: maximum"), "variante : variation annuelle brute": T("autre définition : variation annuelle brute", "other definition: raw annual change"),
            "variante : ecart a la moyenne des 4 trimestres": T("autre définition : écart à la moyenne de 4 trimestres", "other definition: gap to 4-quarter mean"),
            "placebo : rendement des 5 seances AVANT": T("placebo : rendement des 5 séances avant", "placebo: return over the 5 sessions before"),
            "date approchee de publication (fin + 15 j)": T("date de publication plus réaliste (+15 jours)", "more realistic release date (+15 days)"),
            "correlation de Pearson (sensible aux extremes)": T("corrélation de Pearson", "Pearson correlation")}
    items = [{"n": noms.get(k, k), "v": v, "c": "#9a5528" if k == "reference" else "#c69a78"} for k, v in eca.items() if k != "evenement le plus influent"]
    return H('<p class="titre-fig">' + T("Corrélation de rang surprise ECA → rendement à 20 séances, selon la définition", "Rank correlation ECA surprise → 20-session return, by definition") + "</p>",
             f'<div class="v3-graph" data-v3-barres="{barres_attr(items, marge=330, min=-.1, max=.45, titre="ECA", f="nb")}"></div>',
             "<ul><li>" + T(f"Le lien disparaît avec une autre définition de la surprise ({nf(eca['variante : variation annuelle brute'], 2)} et {nf(eca['variante : ecart a la moyenne des 4 trimestres'], 2)}) et en corrélation de Pearson ({nf(eca['correlation de Pearson (sensible aux extremes)'], 2)}).", f"The link disappears with another definition of the surprise ({nf(eca['variante : variation annuelle brute'], 2)} and {nf(eca['variante : ecart a la moyenne des 4 trimestres'], 2)}) and with a Pearson correlation ({nf(eca['correlation de Pearson (sensible aux extremes)'], 2)}).") + "</li>",
             "<li>" + T(f"Datation : les dates utilisées sont une marge prudente (fin de trimestre + 25 jours), pas les dates réelles de publication. Avec une date plus réaliste, ρ tombe à {nf(eca['date approchee de publication (fin + 15 j)'], 2)}.", f"Dating: the dates used are a cautious margin (quarter end + 25 days), not actual release dates. With a more realistic date, ρ falls to {nf(eca['date approchee de publication (fin + 15 j)'], 2)}.") + "</li>",
             "<li>" + T("Révisions : les valeurs disponibles sont les chiffres révisés, pas ceux publiés à l'époque. Le projet principal avait écarté les études d'événement ECA pour cette raison.", "Revisions: the available values are revised figures, not those published at the time. The main project had excluded ECA event studies for this reason.") + "</li>",
             "<li>" + T(f"Le placebo, qui mesure le rendement des 5 séances avant la publication, donne déjà {nf(eca['placebo : rendement des 5 seances AVANT'], 2)}. Une fois corrigé pour les 40 calculs exploratoires qui l'ont fait apparaître, p = 1.", f"The placebo, which measures the return over the 5 sessions before release, already gives {nf(eca['placebo : rendement des 5 seances AVANT'], 2)}. Once corrected for the 40 exploratory computations that brought it to light, p = 1.") + "</li></ul>",
             source(T("Série négociable de New York, 38 trimestres (2017-2026). Barres foncées : définition du protocole. Ce n'est pas une découverte indépendante : le lien a été remarqué parmi de nombreux calculs descriptifs.", "New York tradable series, 38 quarters (2017-2026). Dark bar: protocol definition. This is not an independent discovery: the link was noticed among many descriptive computations.")))


def antic_londres():
    lo, hol = D()["londres"], holm()
    corr = {r["relation"]: r["corr"] for r in lo["correlations"]}
    co = lo["cointegration"]
    lco = [[(("quotidienne" if "quot" in r["frequence"] else "hebdomadaire") if L.LANG == "fr" else ("daily" if "quot" in r["frequence"] else "weekly")), r["periode"], nf(r["n"]), pv(r["p_engle_granger"]),
            T("oui", "yes") if r["cointegre_johansen_95"] else T("non", "no")] for r in co]
    noms_r = {"reference": T("référence", "reference"), "5 blocs de 60 seances": T("blocs de 60 séances", "60-session blocks"), "1 ecart decale (t-1)": T("écart décalé d'une séance", "spread lagged one session"),
              "2 cible decalee (t+1 a t+1+h)": T("cible décalée d'une séance", "target shifted one session"), "3 sans fenetres d'echeance": T("sans les fenêtres de changement d'échéance", "without contract-roll windows"),
              "4 avec controle de la pente": T("avec contrôle de la pente de la courbe", "controlling for the curve slope")}
    lr = [[str(r["horizon"]), noms_r[r["controle"]], nf(r["n"]), (pc(r["gain"], 1, True), "c-pos" if r["p"] < .05 else ""), pv(r["p"]), pc(r["gain_2012_2021"], 1, True) if r["gain_2012_2021"] is not None else "–"]
          for r in lo["refutation"] if r["serie"] == "negociable"]
    dm = {r["test"]: r for r in lo["decisions"]}
    return H(
        "<ul><li>" + T(f"Transmission : les rendements du même jour sont corrélés à {nf(corr['ny(t) et ldn(t)'], 2)}. Les corrélations d'un jour sur l'autre sont nulles ({nf(corr['ny(t-1) -> ldn(t)'], 3)} de New York vers Londres, {nf(corr['ldn(t-1) -> ny(t)'], 3)} de Londres vers New York) : aucun marché ne précède l'autre de façon exploitable à un jour.",
                       f"Transmission: same-day returns are correlated at {nf(corr['ny(t) et ldn(t)'], 2)}. Day-to-day correlations are nil ({nf(corr['ny(t-1) -> ldn(t)'], 3)} from New York to London, {nf(corr['ldn(t-1) -> ny(t)'], 3)} from London to New York): neither market leads the other in an exploitable way at one day.") + "</li>",
        "<li>" + T("Relation de long terme (cointégration, Londres converti en dollars) : instable selon la méthode et la période. L'ajustement se fait des deux côtés, ce qui ne permet pas de désigner un marché directeur.", "Long-run relation (cointegration, London converted to dollars): unstable across methods and periods. Adjustment happens on both sides, which makes it impossible to name a leading market.") + "</li></ul>",
        tableau([T("Fréquence", "Frequency"), T("Période", "Period"), "n", T("p Engle-Granger", "Engle-Granger p"), T("Cointégration (Johansen, 95 %)", "Cointegration (Johansen, 95%)")], lco, num={2, 3},
                legende=T("Cointégration des log-prix", "Cointegration of log prices")),
        "<p>" + T(f"Résultat prédictif exploratoire : l'écart Londres-New York, centré-réduit, réduit l'erreur de prévision du rendement de New York de {pc(dm['P13']['gain'], 1)} à 5 séances (p = {pv(dm['P13']['p'])}) et de {pc(dm['P14']['gain'], 1)} à 20 séances (p = {pv(dm['P14']['p'])}). Après correction pour 14 tests : p = {pv(hol['P13'])} et {pv(hol['P14'])}. Non retenu.",
                  f"Exploratory predictive result: the standardised London-New York spread reduces the forecast error of the New York return by {pc(dm['P13']['gain'], 1)} at 5 sessions (p = {pv(dm['P13']['p'])}) and {pc(dm['P14']['gain'], 1)} at 20 sessions (p = {pv(dm['P14']['p'])}). After correction for 14 tests: p = {pv(hol['P13'])} and {pv(hol['P14'])}. Not retained.") + "</p>",
        tableau([T("Horizon", "Horizon"), T("Contrôle (fixé avant le calcul)", "Check (set before computation)"), "n", T("Gain d'erreur", "Error gain"), "p", T("Gain 2012-2021", "Gain 2012-2021")], lr, num={2, 3, 4, 5},
                legende=T("Contrôles de réfutation, série négociable", "Refutation checks, tradable series")))


# =========================================================================== encadres des pages existantes
def accueil_tableau_de_bord(conclusions=True):
    p, D_ = P(), D()
    h20 = p["horizons"]["20"]
    q = h20["prix_quantiles"]
    k = marche()
    ic = lab("risk_m3_editions.csv").iloc[-1]
    C = D_["chiffres"]
    n = C["tests"]
    tuiles = "".join([
        tuile(T("Dernier prix (CC=F)", "Latest price (CC=F)"), nf(p["prix_reference"]) + " $/t", T(f"clôture du {date_longue(p['date_reference'])}", f"close of {date_longue(p['date_reference'])}"), True, "marche.html"),
        tuile(T("Variation récente", "Recent change"), pc(k["var1"], 1, True), T(f"sur la séance ; {pc(k['var20'], 1, True)} sur 20 séances", f"on the session; {pc(k['var20'], 1, True)} over 20 sessions")),
        tuile(T("Volatilité récente", "Recent volatility"), pc(k["vol20"], 0), T("annualisée, 20 dernières séances", "annualised, last 20 sessions")),
        tuile(T("Forte volatilité, 20 prochaines séances", "High volatility, next 20 sessions"), pc(h20["p_volatilite_haute"], 0), T(f"probabilité estimée ; fréquence historique {pc(h20['frequence_historique_volatilite_haute'], 0)}", f"estimated probability; historical frequency {pc(h20['frequence_historique_volatilite_haute'], 0)}"), True, "previsions.html#volatilite"),
        tuile(T("Intervalle à 80 %, 20 séances", "80% interval, 20 sessions"), f"{nf(q['0.100'])} – {nf(q['0.900'])}", T("$/t, sans direction supposée", "$/t, no direction assumed"), False, "previsions.html#eventail"),
        tuile(T(f"Solde mondial {ic['campagne']} (ICCO)", f"World balance {ic['campagne']} (ICCO)"), nf(ic["solde_3"]) + " kt", T(f"stocks/broyages {nf(ic['ratio_3'], 1)} % ; bulletin du {date_longue(str(ic['date'])[:10])}", f"stocks/grindings {nf(ic['ratio_3'], 1)}%; bulletin of {date_longue(str(ic['date'])[:10])}"), False, "fondamentaux.html")])
    if not conclusions:
        return H(f'<div class="v3-tuiles">{tuiles}</div>',
                 source(T(f"Prévisions calculées le {horodatage(p['genere_le_utc'])} à partir de la clôture du {date_longue(p['date_reference'])}. Données Yahoo Finance (CC=F, retardées) et bulletins de l'ICCO.", f"Forecasts computed on {horodatage(p['genere_le_utc'])} from the close of {date_longue(p['date_reference'])}. Yahoo Finance data (CC=F, delayed) and ICCO bulletins.")))
    return H(
        bandeau(T("Le site ne prétend pas connaître la direction future du prix : aucun des modèles testés ne la prévoit de façon démontrée. Les chiffres ci-dessous décrivent l'état du marché et l'ampleur probable des mouvements.", "The site does not claim to know the future direction of the price: none of the tested models forecasts it in a demonstrated way. The figures below describe the state of the market and the likely size of moves."), classe=""),
        f'<div class="v3-tuiles">{tuiles}</div>',
        source(T(f"Prévisions calculées le {horodatage(p['genere_le_utc'])} à partir de la clôture du {date_longue(p['date_reference'])}. Données Yahoo Finance (CC=F, retardées) et bulletins de l'ICCO.", f"Forecasts computed on {horodatage(p['genere_le_utc'])} from the close of {date_longue(p['date_reference'])}. Yahoo Finance data (CC=F, delayed) and ICCO bulletins.")),
        f"<h3>{T('Dernières conclusions scientifiques', 'Latest scientific conclusions')}</h3>",
        "<ul><li>" + T(f"{C['tests']} tests de décision dans cinq programmes de recherche : {C['retenus']} résultats retenus, tous sur la volatilité ou la dispersion du prix.", f"{C['tests']} decision tests across five research programmes: {C['retenus']} retained results, all on price volatility or dispersion.") + "</li>"
        "<li>" + T("Direction du prix : aucune prévision robuste, de 1 séance à 12 mois, quelles que soient les données (prix, fondamentaux, météo, satellite, options).", "Price direction: no robust forecast, from 1 session to 12 months, whatever the data (prices, fundamentals, weather, satellite, options).") + "</li>"
        "<li>" + T("Volatilité : prévisible en partie, surtout à court terme ; la probabilité d'un épisode de forte volatilité à 20 séances est le principal résultat positif récent.", "Volatility: partly forecastable, especially in the short term; the probability of a high-volatility episode at 20 sessions is the main recent positive result.") + "</li>"
        "<li>" + T("Distributions de prix : bien calibrées, mais le modèle HAR ne fait pas mieux qu'un GARCH ou une EWMA.", "Price distributions: well calibrated, but the HAR model does no better than a GARCH or an EWMA.") + "</li>"
        "<li>" + T("Le prix devance souvent les révisions de l'ICCO, mais ce lien ne passe plus la correction pour tests multiples et ne prévoit rien hors échantillon.", "The price often leads ICCO revisions, but this link no longer survives the multiple-testing correction and forecasts nothing out of sample.") + "</li></ul>",
        '<div class="v3-acces">'
        f'<a href="previsions.html"><b>{T("Prévisions & Risques", "Forecasts & Risk")}</b><span>{T("Éventail des prix, intervalles, calculateur de probabilités", "Price fan, intervals, probability calculator")}</span></a>'
        f'<a href="suivi.html"><b>{T("Suivi prospectif", "Live Forecast Tracking")}</b><span>{T("Prévisions enregistrées avant le résultat", "Forecasts recorded before the outcome")}</span></a>'
        f'<a href="laboratoire.html"><b>{T("Laboratoire de recherche", "Research Lab")}</b><span>{T(f"Les {n} tests, filtrables", f"All {n} tests, filterable")}</span></a>'
        f'<a href="anticipations.html"><b>{T("Anticipations du marché", "Market expectations")}</b><span>{T("ICCO, broyages, Londres-New York", "ICCO, grindings, London-New York")}</span></a></div>')


def marche_p7():
    """Bandeau P7 de la page Marche (tableau de bord Quarto) : texte Markdown, rendu dans une ligne du tableau de bord."""
    p = P()
    h20 = p["horizons"]["20"]
    return (f'**{T("Forte volatilité dans les 20 prochaines séances", "High volatility over the next 20 sessions")} : {pc(h20["p_volatilite_haute"], 0)}** '
            f'({T("probabilité estimée", "estimated probability")} ; {T("fréquence historique", "historical frequency")} {pc(h20["frequence_historique_volatilite_haute"], 0)} ; '
            f'{T("seuil : volatilité annualisée de", "threshold: annualised volatility of")} {pc(h20["seuil_volatilite_haute_annualisee"], 0)}). '
            f'{T("Calcul du", "Computed on")} {horodatage(p["genere_le_utc"])}. [{T("Méthode et performances", "Method and performance")}](previsions.html#volatilite) · '
            f'[{T("Prévisions & Risques", "Forecasts & Risk")}](previsions.html)')


def fond_icco_maj():
    return maj(f"Ce résultat a été réexaminé dans le Risk Engine avec les révisions de production, de broyages, de stocks et du solde (14 tests au total). La corrélation de −0,386 est reproduite à l'identique, mais sa p corrigée passe à {pv(holm()['P11'])} : le lien n'est plus retenu. Une régression fondée sur ce lien prévoit en outre moins bien la révision suivante que « révision nulle ». Détails sur la page <a href=\"anticipations.html#icco\">Anticipations du marché</a>.",
               f"This result was re-examined in the Risk Engine with revisions of production, grindings, stocks and the balance (14 tests in total). The −0.386 correlation is reproduced exactly, but its corrected p rises to {pv(holm()['P11'])}: the link is no longer retained. A regression built on this link also forecasts the next revision less well than \"zero revision\". Details on the <a href=\"anticipations.html#icco\">Market expectations</a> page.")


def fond_laboratoires():
    fl = [[T("Les fondamentaux prévoient-ils le rendement à 20, 60, 120 séances ?", "Do fundamentals forecast returns at 20, 60, 120 sessions?"), T("ICCO (production, broyages, stocks, ratio stocks/broyages, solde), stocks certifiés ICE, FAOSTAT", "ICCO (production, grindings, stocks, stocks-to-grindings ratio, balance), ICE certified stocks, FAOSTAT"), T("Non : 0 test retenu sur 30 ; tous les modèles font moins bien que la marche aléatoire", "No: 0 of 30 tests retained; all models do worse than the random walk")],
          [T("Peut-on prévoir la production ivoirienne et ghanéenne ?", "Can Ivorian and Ghanaian production be forecast?"), T("pluie, température, humidité du sol, végétation", "rainfall, temperature, soil moisture, vegetation"), T("Non : pas mieux que « pas de changement » (H1)", "No: no better than \"no change\" (H1)")],
          [T("Le prix dérive-t-il après une publication ICCO ?", "Does the price drift after an ICCO release?"), T("bulletins ICCO", "ICCO bulletins"), T("Non : aucun gain après correction (H3)", "No: no gain after correction (H3)")],
          [T("Le prix devance-t-il les révisions de production, broyages, stocks, solde ?", "Does the price lead revisions of production, grindings, stocks, balance?"), T("47 révisions ICCO", "47 ICCO revisions"), T("Signe attendu pour l'offre (ρ de −0,28 à −0,39), aucun pour les broyages ; non retenu après correction", "Expected sign for supply (ρ from −0.28 to −0.39), none for grindings; not retained after correction")]]
    return H(tableau([T("Question", "Question"), T("Données", "Data"), T("Résultat", "Result")], fl))


def fond_climat():
    cm = lab("avance_crop_modeles.csv")
    clim = ["ridge", "elasticnet", "gam", "retards", "hierarchique", "simple"]
    lignes = []
    for (pays, dte), g in cm.groupby(["pays", "date"]):
        g = g.set_index("modele")
        b = g.loc[[m for m in clim if m in g.index], "rmse"].idxmin()
        lignes.append([{"CIV": T("Côte d'Ivoire", "Côte d'Ivoire"), "GHA": "Ghana"}[pays], {"A": T("A (début de campagne)", "A (start of season)"), "B": T("B (mi-campagne)", "B (mid-season)")}.get(dte, dte), b,
                       nf(g.loc[b, "rmse"], 3), nf(g.loc["zero", "rmse"], 3), nf(g.loc["moyenne", "rmse"], 3)])
    nd = lab("avance_crop_ndvi.csv")
    x, z = nd[nd.modele.str.contains("ndvi")].rmse, nd[nd.modele == "zero"].rmse
    return H(
        tableau([T("Pays", "Country"), T("Date de prévision", "Forecast date"), T("Meilleur modèle climatique", "Best climate model"), T("Erreur", "Error"), T("« Pas de changement »", "\"No change\""), T("Moyenne passée", "Past mean")], lignes, num={3, 4, 5},
                legende=T("Prévision de la variation de production (erreur quadratique moyenne, logarithme)", "Forecast of the change in production (root mean squared error, log)")),
        "<ul><li>" + T("Aucun modèle climatique ne bat les deux références naïves de façon nette ; plusieurs font moins bien.", "No climate model clearly beats the two naive references; several do worse.") + "</li>"
        "<li>" + T(f"Ajouter la végétation MODIS ne change rien : erreur de {nf(x.min(), 3)} à {nf(x.max(), 3)}, contre {nf(z.min(), 3)} à {nf(z.max(), 3)} pour « pas de changement ». La moitié des images ({pc(.51, 0)}) sont gênées par les nuages.",
                   f"Adding MODIS vegetation changes nothing: error from {nf(x.min(), 3)} to {nf(x.max(), 3)}, against {nf(z.min(), 3)} to {nf(z.max(), 3)} for \"no change\". Half of the images ({pc(.51, 0)}) are hampered by clouds.") + "</li>"
        "<li>" + T("Dans l'échantillon, certaines corrélations sont fortes (jusqu'à 0,49 en valeur absolue au Ghana), mais avec 24 saisons et des dizaines d'indicateurs, de telles valeurs apparaissent aussi par hasard : elles ne tiennent pas hors échantillon.", "In sample, some correlations are strong (up to 0.49 in absolute value in Ghana), but with 24 seasons and dozens of indicators such values also arise by chance: they do not hold out of sample.") + "</li>"
        "<li>" + T("Du climat au prix : la « surprise » de récolte ainsi estimée ne prévoit pas le rendement à 5, 20, 60 ou 120 séances (hypothèse H2, aucun gain après correction).", "From climate to price: the harvest \"surprise\" estimated this way does not forecast returns at 5, 20, 60 or 120 sessions (hypothesis H2, no gain after correction).") + "</li></ul>")


def evaluation_maj():
    n = D()["chiffres"]["tests"]
    return maj(f"Ce bilan couvre les 90 comparaisons de modèles de prévision de l’étude V2 (une comparaison = un modèle, une cible, un horizon) ; les 6 autres tests de la V2 (réactions aux publications et révisions de l’ICCO) sont sur les pages Fondamentaux et Anticipations. Elles font partie des {n} tests de décision du projet, qui comptent aussi la première version, les stratégies et les quatre laboratoires, avec les mêmes conclusions sur la direction du prix. La volatilité de la séance suivante est désormais prévue mieux que par le HAR de référence grâce aux plus hauts et plus bas (Cacao Lab). Voir le <a href=\"laboratoire.html\">laboratoire de recherche</a>.",
               f"This summary covers the 90 forecasting-model comparisons of the V2 study (one comparison = one model, one target, one horizon); the V2's 6 other tests (reactions to ICCO releases and revisions) are on the Fundamentals and Market expectations pages. They are part of the project's {n} decision tests, which also include the first version, the strategies and the four labs, with the same conclusions on price direction. Next-session volatility is now forecast better than by the reference HAR thanks to highs and lows (Cacao Lab). See the <a href=\"laboratoire.html\">research lab</a>.")


def methode_v3():
    v = P()["version_modele"]
    return H(f"""<ul><li><b>{T("Moteur de prévision", "Forecasting engine")}</b> : {T("régression HAR du logarithme de la volatilité future sur les volatilités passées (5, 20, 60 séances), estimée sur tout l'historique public ; distribution des rendements par résidus historiques filtrés ; aucune dérive. Version", "HAR regression of log future volatility on past volatilities (5, 20, 60 sessions), estimated on the whole public history; return distribution from filtered historical residuals; no drift. Version")} {e(v)}.</li>
<li><b>{T("Données", "Data")}</b> : {T("Yahoo Finance CC=F, mis à jour chaque soir par la tâche existante. Les sauts de changement d'échéance sont repérés par une règle mécanique (volume revenu au-dessus de 1 000 contrats après 3 séances sous 100) ; elle reproduit les 106 sauts de la base d'étude.", "Yahoo Finance CC=F, updated each evening by the existing task. Contract-roll jumps are detected by a mechanical rule (volume back above 1,000 contracts after 3 sessions below 100); it reproduces the 106 jumps of the study dataset.")}</li>
<li><b>{T("Registre prospectif", "Prospective register")}</b> : {T("ajout seul, horodatage UTC réel, statut fixé à l'émission (prospective seulement avant l'ouverture de la première séance de l'horizon), version du modèle et empreintes du code et des données.", "append-only, actual UTC timestamp, status fixed at issue (prospective only before the first session of the horizon opens), model version and fingerprints of code and data.")}</li>
<li><b>{T("Fraîcheur", "Freshness")}</b> : {T(f"si le dernier cours a plus de {FRAICHEUR_MAX_JOURS} jours, les pages le signalent ; une prévision n'est jamais présentée comme récente si elle ne l'est pas.", f"if the latest price is more than {FRAICHEUR_MAX_JOURS} days old, pages say so; a forecast is never presented as recent if it is not.")}</li>
<li><b>{T("Résultats affichés", "Results shown")}</b> : {T("repris des fichiers de résultats des laboratoires, sans nouveau calcul statistique ; seuls des résultats agrégés des données Bloomberg sous licence sont publiés.", "taken from the labs' result files, without new statistical computation; only aggregated results from licensed Bloomberg data are published.")}</li></ul>""")


# Page Laboratoire : contenus pedagogiques (voir _labo3.py).
from _labo3 import *  # noqa: E402,F401,F403
from _accueil3 import *  # noqa: E402,F401,F403
from _parcours3 import *  # noqa: E402,F401,F403
