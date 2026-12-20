"""Composants des pages V2 (phases 2 a 7). Tous les chiffres viennent de outputs/metriques."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from IPython.display import HTML

import _lib as L
from _lib import BLEU, BRUN, ENCRE, GRIS, GRIS_CLAIR, lire, nb, pc, pval, style, tableau, tr

VOILE80, VOILE95 = "rgba(154,85,40,.20)", "rgba(154,85,40,.09)"
EPISODES = ["2008-2009", "2016-2017", "2020-2021", "2023-2025"]


def ep(x):
    return x if L.LANG == "fr" else x.replace("-", "–")


def prix() -> pd.Series:
    return pd.read_parquet(L.RACINE / "data/processed/dataset_quotidien.parquet", columns=["cacao_close"])["cacao_close"]


def jour(d, court=False) -> str:
    d = pd.Timestamp(d)
    fr = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
    en = "January February March April May June July August September October November December".split()
    if court:
        return d.strftime("%d/%m/%Y") if L.LANG == "fr" else f"{d.day} {en[d.month - 1][:3]} {d.year}"
    return f"{d.day}{'er' if d.day == 1 and L.LANG == 'fr' else ''} {(fr if L.LANG == 'fr' else en)[d.month - 1]} {d.year}"


def mois(p) -> str:
    return jour(f"{p}-01").split(" ", 1)[1]


def seances(h) -> str:
    return tr(f"{h} séances", f"{h} sessions")


NOMS = {"ar": ("AR", "AR"), "arx": ("ARX (courbe, fonds, dollar)", "ARX (curve, funds, dollar)"), "ms_ar": ("AR à régimes (MS-AR)", "Regime-switching AR (MS-AR)"),
        "lasso_ols": ("LASSO + OLS", "LASSO + OLS"), "har_rv": ("HAR-RV", "HAR-RV"), "har_rv_x": ("HAR-RV-X", "HAR-RV-X"), "garch": ("GARCH", "GARCH"), "egarch": ("EGARCH", "EGARCH"),
        "ms_volatilite": ("Volatilité à régimes", "Regime-switching volatility"), "har_regimes": ("HAR à régimes", "Regime HAR"), "melange": ("Mélange HAR / HAR-RV-X selon le régime", "HAR / HAR-RV-X blend by regime"),
        "moyenne_simple": ("Hybride : moyenne simple", "Hybrid: simple average"), "erreur_inverse": ("Hybride : erreur inverse", "Hybrid: inverse error"), "poids_optimaux": ("Hybride : poids optimaux", "Hybrid: optimal weights"),
        "solde": ("Solde mondial (ICCO)", "World balance (ICCO)"), "ecart_valeur": ("Écart entre prix et stocks", "Gap between price and stocks"), "pente": ("Pente de la courbe", "Curve slope"),
        "combinaison": ("Moyenne de cinq prévisions", "Average of five forecasts")}


def nom(m) -> str:
    return NOMS[m][L.LANG == "en"] if m in NOMS else L.nom_bench(m)[0].upper() + L.nom_bench(m)[1:]


def decisions() -> pd.DataFrame:
    """Les 78 decisions sur rendement et volatilite en seances, plus la colonne du bloc d'origine."""
    a = lire("lasso_decisions").query("cible != 'sens'").assign(modele="lasso_ols", bloc="LASSO + OLS")
    return pd.concat([a] + [lire(f"v2_phase{k}_decisions").assign(bloc=str(k)) for k in (2, 3, 6)], ignore_index=True)


def faits() -> dict:
    t = [lire("lasso_decisions")] + [lire(f"v2_phase{k}_decisions") for k in (2, 3, 5, 6)]
    assert not any(x.performant.any() for x in t), "Le texte des pages suppose qu'aucun modele n'est performant"
    m = lire("v2_phase2_metriques").query("cible == 'volatilite' and periode == 'finale'").set_index(["horizon", "modele"])
    i = lire("v2_site_intervalles").set_index(["horizon", "methode", "periode"])
    ident = lire("v2_phase3_identification").set_index(["classement", "periode"])
    ep_ = lire("v2_phase3_episodes")
    par = lire("v2_phase3_parametres").query("annee_test == 0").iloc[0]
    rev = lire("v2_phase5_revisions").set_index("test").loc["rendement entre editions"]
    ev = lire("v2_phase4_evenements")
    assert len(ep_) == 1 and not (ev.p_ny_holm < .05).any() and rev.p_holm < .05 and (lire("v2_phase4_icco_tests").p_holm > .05).all(), "Le texte suppose ces resultats"
    p = prix()
    u, v = "liee a la volatilite prevue", "erreurs passees"
    return dict(n_modeles=sum(len(x) for x in t), har20=m.loc[(20, "har"), "r2_vs_moyenne"], dernier=p.iloc[-1], date=jour(p.index[-1]), vols=[par.volatilite_1, par.volatilite_2, par.volatilite_3],
                fausses=ident.loc[("temps_reel", "2010-2023"), "part_agitee"], debut=jour(ep_.debut_apres_coup[0]), fin=jour(ep_.fin_apres_coup[0]), retard=int(ep_.retard_temps_reel[0]),
                rho=rev.rho, rho_p=rev.p_holm, n_rev=int(rev.n), n_ev=len(ev), p_ev=ev.p_ny.min(), p_ev_holm=ev.p_ny_holm.min(),
                **{f"c{n}_{h}": i.loc[(h, u, "2022-2026"), f"couverture{n}"] for h in (5, 20, 60, 120) for n in (80, 95)}, a80_5=i.loc[(5, v, "2022-2026"), "couverture80"])


# --- Synthese -------------------------------------------------------------------------------------------------
def fig_prix_regime() -> go.Figure:
    p, r = prix(), pd.read_csv(L.MET / "v2_site_regimes.csv", parse_dates=["date"]).set_index("date")
    fig = go.Figure(go.Scatter(x=p.index[p.index >= "2010"], y=p[p.index >= "2010"], mode="lines", line=dict(color=BRUN, width=1.6), hovertemplate="%{x|%d/%m/%Y}<br>%{y:,.0f} $/t<extra></extra>"))
    a = (r.proba_temps_reel > .5).to_numpy()
    b = np.flatnonzero(np.diff(np.r_[0, a.astype(int), 0]))
    for i, j in zip(b[::2], b[1::2]):
        fig.add_vrect(x0=r.index[i], x1=r.index[min(j, len(r) - 1)], fillcolor="#dcd3c5", opacity=.75, line_width=0, layer="below")
    fig.update_yaxes(title="$/t", rangemode="tozero", tickformat=",.0f")
    return style(fig, tr("Prix du cacao et périodes jugées agitées en temps réel", "Cocoa price and periods flagged as turbulent in real time"), 340, 65)


def tab_constats() -> HTML:
    lien = lambda u, f, e: f'<a style="white-space:nowrap" href="{u}.html">{tr(f, e)}</a>'
    oui, non, part = tr("<b>Oui</b>", "<b>Yes</b>"), tr("<b>Non</b>", "<b>No</b>"), tr("<b>En partie</b>", "<b>Partly</b>")
    F = faits()
    x = [
        (tr("Peut-on prévoir le prix ?", "Can the price be forecast?"), non, tr("Aucun modèle ne bat de façon démontrée « le prix ne bouge pas », de 5 séances à 12 mois", "No model is proven to beat “the price does not move”, from 5 sessions to 12 months"), lien("evaluation", "Évaluation", "Evaluation")),
        (tr("Peut-on prévoir sa volatilité ?", "Can its volatility be forecast?"), part, tr(f"Un modèle simple, le HAR, en explique {pc(F['har20'])} à 20 séances. Aucun modèle plus complexe ne fait mieux de façon prouvée", f"A simple model, the HAR, explains {pc(F['har20'])} of it at 20 sessions. No more complex model is proven better"), lien("prevision", "Prévision", "Forecasting")),
        (tr("Le marché a-t-il changé de régime ?", "Has the market changed regime?"), oui, tr(f"La volatilité a atteint un niveau inédit du {F['debut']} au {F['fin']}", f"Volatility reached an unprecedented level from {F['debut']} to {F['fin']}"), lien("regimes", "Régimes", "Regimes")),
        (tr("Une variable annonce-t-elle le prix de façon stable ?", "Does any variable consistently signal the price?"), non, tr("Aucune des 287 variables testées par le LASSO", "None of the 287 variables tested by the LASSO"), lien("selection", "Sélection LASSO", "LASSO selection")),
        (tr("Le marché devance-t-il les statistiques officielles ?", "Is the market ahead of official statistics?"), tr("<b>Indice</b>", "<b>Evidence</b>"), tr("Le prix monte plutôt avant les révisions de l’ICCO vers le déficit ; lien non retenu au dernier réexamen (p corrigée 0,055)", "The price tends to rise before ICCO revisions towards a deficit; link not retained at the latest re-examination (corrected p 0.055)"), lien("fondamentaux", "Fondamentaux", "Fundamentals")),
    ]
    return tableau([list(l) for l in x], ["Question", tr("Réponse", "Answer"), tr("Résultat", "Result"), tr("Détail", "Details")])


# --- Analyse historique ---------------------------------------------------------------------------------------
def fig_ruptures() -> go.Figure:
    r = np.log(prix()).diff()
    g = r.groupby(r.index.to_period("M"))
    v = (g.std() * np.sqrt(252))[g.size() >= 10]
    t = lire("v2_phase3_ruptures").query("serie == 'log-volatilite'")
    x = v.index.to_timestamp()
    fig = go.Figure(go.Scatter(x=x, y=100 * v, mode="lines", line=dict(color=GRIS_CLAIR, width=1.5), hovertemplate=tr("%{x|%m/%Y} : %{y:.0f} %", "%{x|%b %Y}: %{y:.0f}%") + "<extra></extra>"))
    bornes = [x[0], *[pd.Timestamp(d + "-01") for d in t.rupture], x[-1]]
    niveaux = [np.exp(t.moyenne_avant.iloc[0]), *np.exp(t.moyenne_apres)]
    for a, b, n in zip(bornes[:-1], bornes[1:], niveaux):
        fig.add_scatter(x=[a, b], y=[100 * n, 100 * n], mode="lines", line=dict(color=BRUN, width=3), hoverinfo="skip")
        fig.add_annotation(x=a + (b - a) / 2, y=100 * n, text=f"<b>{pc(n)}</b>", showarrow=False, yshift=13, bgcolor="rgba(255,255,255,.85)", font=dict(color=ENCRE))
    fig.update_yaxes(ticksuffix=tr(" %", "%"), rangemode="tozero", title=tr("Volatilité annualisée", "Annualised volatility"))
    return style(fig, tr("Trois ruptures de la volatilité : " + ", ".join(mois(d) for d in t.rupture), "Three breaks in volatility: " + ", ".join(mois(d) for d in t.rupture)), 350, 65)


def tab_episodes() -> HTML:
    e = lire("v2_phase4_episodes").set_index("episode")
    s = lire("v2_phase4_soldes").set_index("campagne").solde_pct_broyages
    camp = {"2008-2009": None, "2016-2017": "2016/17", "2020-2021": "2020/21", "2023-2025": "2023/24"}
    lig = [[ep(k), pc(e.rendement[k], 0, True), pc(e.plus_forte_baisse[k], 0, True), pc(e.volatilite[k]), f"{pc(s[camp[k]] / 100, 1, True)} ({camp[k]})" if camp[k] else tr("non relevé", "not recorded")] for k in EPISODES]
    return tableau(lig, [tr("Épisode", "Episode"), tr("Rendement", "Return"), tr("Plus forte baisse", "Largest fall"), tr("Volatilité", "Volatility"), tr("Solde mondial, % des broyages", "World balance, % of grindings")], {1, 2, 3, 4})


EVEN = {"2008-09-15": ("Faillite de Lehman Brothers", "Lehman Brothers bankruptcy"), "2011-01-24": ("Côte d’Ivoire : appel à suspendre les exportations", "Côte d’Ivoire: call to suspend exports"),
        "2011-04-11": ("Arrestation de Laurent Gbagbo", "Arrest of Laurent Gbagbo"), "2017-03-30": ("Côte d’Ivoire : prix garanti baissé de 36 %", "Côte d’Ivoire: guaranteed price cut by 36%"),
        "2019-06-12": ("Côte d’Ivoire et Ghana : ventes à terme suspendues", "Côte d’Ivoire and Ghana: forward sales suspended"), "2019-07-10": ("Prime de 400 $ la tonne pour les planteurs", "$400 per tonne premium for farmers"),
        "2020-03-11": ("L’OMS qualifie la COVID-19 de pandémie", "WHO calls COVID-19 a pandemic"), "2023-07-13": ("Côte d’Ivoire : arrêt des ventes à terme 2023/24", "Côte d’Ivoire: 2023/24 forward sales halted"),
        "2024-01-25": ("Côte d’Ivoire : arrêt des ventes à terme 2024/25", "Côte d’Ivoire: 2024/25 forward sales halted"), "2024-04-05": ("Ghana : prix garanti relevé de 58 %", "Ghana: guaranteed price raised by 58%"),
        "2024-09-30": ("Côte d’Ivoire : prix au producteur fixé au-dessus du Ghana", "Côte d’Ivoire: farmgate price set above Ghana’s"), "2025-11-14": ("États-Unis : cacao retiré des droits réciproques", "US: cocoa removed from reciprocal tariffs"),
        "2026-02-12": ("Ghana : refonte du prix intérieur", "Ghana: domestic price overhaul")}


def tab_evenements() -> HTML:
    e = lire("v2_phase4_evenements")
    assert set(e.date) == set(EVEN)
    lig = [[jour(r.date, True), f'<a href="{r.url}">{EVEN[r.date][L.LANG == "en"]}</a>', nb(r.z_ny, 1, True), pval(r.p_ny), pval(r.p_ny_holm)] for r in e.itertuples()]
    return tableau(lig, ["Date", tr("Événement et source", "Event and source"), tr("Réaction, en écarts-types", "Reaction, in std. deviations"), "p", tr("p corrigée", "Adjusted p")], {2, 3, 4})


# --- Regimes --------------------------------------------------------------------------------------------------
def fig_regimes() -> go.Figure:
    r = pd.read_csv(L.MET / "v2_site_regimes.csv", parse_dates=["date"])
    fig = go.Figure()
    fig.add_scatter(x=r.date, y=100 * r.proba_temps_reel, mode="lines", line=dict(color=BRUN, width=1.6), name=tr("En temps réel", "In real time"), hovertemplate="%{x|%d/%m/%Y} : %{y:.0f} %<extra></extra>")
    fig.add_scatter(x=r.date, y=100 * r.proba_apres_coup, mode="lines", line=dict(color=BLEU, width=2, dash="dot"), name=tr("Après coup, avec tout l’échantillon", "With hindsight, full sample"), hovertemplate="%{x|%d/%m/%Y} : %{y:.0f} %<extra></extra>")
    fig.update_yaxes(ticksuffix=tr(" %", "%"), range=[0, 103])
    return style(fig, tr("Probabilité d’être dans le régime le plus agité", "Probability of being in the most turbulent regime"), 350, 55, True)


def tab_identification() -> HTML:
    t = lire("v2_phase3_identification").set_index(["classement", "periode"])
    n = {"temps_reel": tr("Modèle, en temps réel", "Model, in real time"), "regle_simple": tr("Règle simple : volatilité sur 60 séances au-dessus du 80e centile passé", "Simple rule: 60-session volatility above its past 80th percentile"), "apres_coup": tr("Modèle, après coup", "Model, with hindsight")}
    return tableau([[n[k], pc(t.part_agitee[(k, "2010-2023")]), pc(t.part_agitee[(k, "2024-2026")]), str(t.episodes[(k, "ensemble")])] for k in n],
                   [tr("Classement", "Classification"), tr("Séances agitées, 2010-2023", "Turbulent sessions, 2010–2023"), tr("Séances agitées, 2024-2026", "Turbulent sessions, 2024–2026"), tr("Nombre d’épisodes", "Number of episodes")], {1, 2, 3})


def tab_par_regime() -> HTML:
    t = lire("v2_phase3_par_regime").query("cible == 'volatilite' and horizon == 20").pivot_table(index="modele", columns=["periode", "regime"], values="rmse")
    k = [("developpement", "calme"), ("developpement", "agite"), ("finale", "calme"), ("finale", "agite")]
    ms = ["har", "har_rv_x", "garch", "melange", "har_regimes", "ms_volatilite", "lasso_ols"]
    mini = t.loc[ms, k].min()
    return tableau([[nom(m)] + [f"<b>{nb(t.loc[m, c], 3)}</b>" if t.loc[m, c] <= mini[c] else nb(t.loc[m, c], 3) for c in k] for m in ms],
                   [tr("Modèle", "Model"), tr("Calme, 2010-2021", "Calm, 2010–2021"), tr("Agité, 2010-2021", "Turbulent, 2010–2021"), tr("Calme, 2022-2026", "Calm, 2022–2026"), tr("Agité, 2022-2026", "Turbulent, 2022–2026")], {1, 2, 3, 4})


# --- Prevision ------------------------------------------------------------------------------------------------
def fig_trajectoire(h: int) -> go.Figure:
    t = pd.read_csv(L.MET / "v2_site_trajectoires.csv", parse_dates=["origine", "cible"]).query("horizon == @h").dropna(subset=["bas80"])
    f = pd.read_csv(L.MET / "v2_site_futur.csv", parse_dates=["origine", "cible"]).query("horizon == @h").iloc[0]
    p = prix()
    p = p[p.index >= t.cible.iloc[0]]
    fig = go.Figure()
    for n, c in ((95, VOILE95), (80, VOILE80)):
        fig.add_scatter(x=pd.concat([t.cible, t.cible[::-1]]), y=pd.concat([t[f"haut{n}"], t[f"bas{n}"][::-1]]), mode="lines", fill="toself", fillcolor=c, line=dict(width=0), hoverinfo="skip", name=tr(f"Fourchette à {n} %", f"{n}% range"))
    fig.add_scatter(x=p.index, y=p, mode="lines", line=dict(color=ENCRE, width=1.5), name=tr("Prix observé", "Observed price"), hovertemplate="%{x|%d/%m/%Y} : %{y:,.0f} $/t<extra></extra>")
    fig.add_scatter(x=t.cible, y=t.prevision, mode="lines", line=dict(color=BRUN, width=1.7), name=tr("Prévision LASSO + OLS, faite avant", "LASSO + OLS forecast, made beforehand"), hovertemplate=tr("prévu", "forecast") + " : %{y:,.0f} $/t<extra></extra>")
    fig.add_scatter(x=t.cible, y=t.ajuste, mode="lines", line=dict(color=BLEU, width=1.4, dash="dot"), visible="legendonly", name=tr("Ajusté après coup, pas une prévision", "Fitted with hindsight, not a forecast"), hovertemplate=tr("ajusté", "fitted") + " : %{y:,.0f} $/t<extra></extra>")
    for n, w in ((95, 2), (80, 5)):
        fig.add_scatter(x=[f.cible, f.cible], y=[f[f"bas{n}"], f[f"haut{n}"]], mode="lines", line=dict(color="#c69a78", width=w), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=[f.cible], y=[f.prevision], mode="markers", marker=dict(color=BRUN, size=8), showlegend=False, hovertemplate=tr("prévu", "forecast") + " : %{y:,.0f} $/t<extra></extra>")
    fig.update_yaxes(type="log", title="$/t", tickvals=[1000, 2000, 3000, 5000, 8000, 12000, 20000], tickformat=",.0f")
    fig.update_xaxes(range=[t.cible.iloc[0], f.cible + pd.Timedelta(days=60)])
    style(fig, tr(f"Prix prévu {h} séances plus tôt et prix observé", f"Price forecast {h} sessions earlier and observed price"), 470, 62, True)
    return fig.update_layout(legend=dict(y=-.12, yanchor="top"), margin=dict(t=14, b=120))


def fig_futur() -> go.Figure:
    f = pd.read_csv(L.MET / "v2_site_futur.csv", parse_dates=["origine", "cible"])
    p = prix().iloc[-130:]
    x = pd.DatetimeIndex([f.origine[0], *f.cible])
    fig = go.Figure()
    for n, c in ((95, VOILE95), (80, VOILE80)):
        h_, b_ = np.r_[f.prix_origine[0], f[f"haut{n}"]], np.r_[f.prix_origine[0], f[f"bas{n}"]]
        fig.add_scatter(x=x.append(x[::-1]), y=np.r_[h_, b_[::-1]], mode="lines", fill="toself", fillcolor=c, line=dict(width=0), hoverinfo="skip", name=tr(f"Fourchette à {n} %", f"{n}% range"))
    fig.add_scatter(x=p.index, y=p, mode="lines", line=dict(color=ENCRE, width=1.6), name=tr("Prix observé", "Observed price"), hovertemplate="%{x|%d/%m/%Y} : %{y:,.0f} $/t<extra></extra>")
    fig.add_scatter(x=[x[0], x[-1]], y=[f.prix_origine[0]] * 2, mode="lines", line=dict(color=GRIS, width=1.5, dash="dash"), name=tr("« Le prix ne bouge pas »", "“The price does not move”"), hoverinfo="skip")
    fig.add_scatter(x=f.cible, y=f.prevision, mode="markers", marker=dict(color=BRUN, size=9, line=dict(color="#fff", width=1.5)), name="LASSO + OLS", hovertemplate="%{x|%d/%m/%Y} : %{y:,.0f} $/t<extra></extra>")
    fig.update_xaxes(tickformat=tr("%m/%Y", "%b %Y"))
    fig.update_yaxes(title="$/t", tickformat=",.0f", rangemode="tozero")
    style(fig, tr("Fourchettes calculées le " + jour(f.origine[0]), "Ranges computed on " + jour(f.origine[0])), 430, 62, True)
    return fig.update_layout(legend=dict(y=-.12, yanchor="top"), margin=dict(t=14, b=110))


def tab_futur() -> HTML:
    f = pd.read_csv(L.MET / "v2_site_futur.csv", parse_dates=["cible"])
    e = lambda a, b: f"{nb(a, 0)} – {nb(b, 0)}"
    return tableau([[seances(r.horizon), jour(r.cible, True), nb(r.prevision, 0), e(r.bas80, r.haut80), e(r.bas95, r.haut95)] for r in f.itertuples()],
                   ["Horizon", tr("Date approximative", "Approximate date"), "LASSO + OLS ($/t)", tr("Fourchette à 80 %", "80% range"), tr("Fourchette à 95 %", "95% range")], {2, 3, 4})


def tab_couverture() -> HTML:
    i = lire("v2_site_intervalles").set_index(["horizon", "methode", "periode"])
    u, v = "liee a la volatilite prevue", "erreurs passees"
    return tableau([[seances(h), pc(i.couverture80[(h, u, "2013-2021")]), f"<b>{pc(i.couverture80[(h, u, '2022-2026')])}</b>", pc(i.couverture80[(h, v, "2022-2026")]), f"<b>{pc(i.couverture95[(h, u, '2022-2026')])}</b>"] for h in (5, 20, 60, 120)],
                   ["Horizon", tr("80 % : 2013-2021", "80%: 2013–2021"), tr("80 % : 2022-2026", "80%: 2022–2026"), tr("80 % : 2022-2026, méthode à largeur fixe", "80%: 2022–2026, fixed-width method"), tr("95 % : 2022-2026", "95%: 2022–2026")], {1, 2, 3, 4})


def fig_volatilite() -> go.Figure:
    v = pd.read_csv(L.MET / "v2_site_volatilite.csv", parse_dates=["origine"])
    fig = go.Figure()
    fig.add_scatter(x=v.origine, y=100 * v.realisee, mode="lines", line=dict(color=GRIS_CLAIR, width=2), name=tr("Volatilité observée ensuite", "Volatility then observed"), hovertemplate="%{x|%d/%m/%Y} : %{y:.0f} %<extra></extra>")
    fig.add_scatter(x=v.origine, y=100 * v.har, mode="lines", line=dict(color=BRUN, width=1.7), name=tr("Prévision HAR", "HAR forecast"), hovertemplate=tr("prévu", "forecast") + " : %{y:.0f} %<extra></extra>")
    fig.update_yaxes(ticksuffix=tr(" %", "%"), rangemode="tozero")
    return style(fig, tr("Volatilité sur les 20 séances suivantes : prévue et observée", "Volatility over the next 20 sessions: forecast and observed"), 360, 55, True)


# --- Fondamentaux ---------------------------------------------------------------------------------------------
def fig_soldes() -> go.Figure:
    s = lire("v2_phase4_soldes")
    fig = go.Figure(go.Bar(x=s.campagne, y=s.solde, marker=dict(color=[BRUN if v < 0 else BLEU for v in s.solde], cornerradius=3), customdata=[pc(v / 100, 1, True) for v in s.solde_pct_broyages],
                           hovertemplate="%{x} : %{y:,.0f} kt (%{customdata} " + tr("des broyages", "of grindings") + ")<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=ENCRE, width=1))
    fig.update_xaxes(type="category", showgrid=False, tickangle=-60)
    fig.update_yaxes(title=tr("Milliers de tonnes", "Thousand tonnes"), tickformat=",.0f")
    return style(fig, tr("Solde mondial du cacao : excédents et déficits par campagne", "World cocoa balance: surpluses and deficits by season"), 370, 65)


def tab_fondamentaux() -> HTML:
    t = lire("v2_phase5_decisions").set_index(["modele", "horizon_mois"])
    return tableau([[nom(m)] + [pc(t.gain_final[(m, h)], 1, True) for h in (3, 6, 12)] + [tr("Non", "No")] for m in ("solde", "ecart_valeur", "pente", "combinaison")],
                   [tr("Modèle", "Model"), tr("3 mois", "3 months"), tr("6 mois", "6 months"), tr("12 mois", "12 months"), tr("Bat les benchmarks ?", "Beats benchmarks?")], {1, 2, 3})


# --- Evaluation -----------------------------------------------------------------------------------------------
def tab_tous(c: str) -> HTML:
    """Gain de chaque modele a chaque horizon : tableau colore, lisible aussi sur un telephone."""
    d = decisions().query("cible == @c and horizon in [5, 20, 60, 120]")
    z = d.pivot_table(index="modele", columns="horizon", values="gain_final").loc[[m for m in NOMS if m in set(d.modele)]]

    def fond(v: float) -> str:
        a, b = np.array([247, 245, 241]), np.array([141, 179, 207] if v > 0 else [217, 162, 125])
        r = (a + (b - a) * min(abs(v) / .4, 1)).round().astype(int)
        return f"background-color:rgb({r[0]},{r[1]},{r[2]}) !important;padding:.42rem .5rem"

    tete = "".join(f'<th class="n" style="padding-right:.5rem">{seances(h)}</th>' for h in z.columns)
    corps = "".join(f"<tr><td>{nom(m)}</td>" + "".join(f'<td class="n" style="{fond(v)}">{pc(v, 1, True)}</td>' for v in z.loc[m]) + "</tr>" for m in z.index)
    return HTML(f'<div class="table-large"><table class="res"><thead><tr><th>{tr("Modèle", "Model")}</th>{tete}</tr></thead><tbody>{corps}</tbody></table></div>')


def tab_bilan() -> HTML:
    n = {"lasso_decisions": (tr("LASSO + OLS et Logistic LASSO", "LASSO + OLS and Logistic LASSO"), tr("rendement, volatilité, sens", "return, volatility, direction")), "v2_phase2_decisions": (tr("Modèles autorégressifs et de volatilité", "Autoregressive and volatility models"), tr("rendement, volatilité", "return, volatility")),
         "v2_phase3_decisions": (tr("Modèles à régimes", "Regime models"), tr("rendement, volatilité", "return, volatility")), "v2_phase5_decisions": (tr("Fondamentaux, de 3 à 12 mois", "Fundamentals, 3 to 12 months"), tr("rendement", "return")),
         "v2_phase6_decisions": (tr("Hybrides (exploratoire)", "Hybrids (exploratory)"), tr("rendement, volatilité", "return, volatility"))}
    lig, tot = [], [0, 0, 0, 0]
    for k, (a, b) in n.items():
        d = lire(k)
        v = [len(d), int((d.gain_final > 1e-9).sum()), int(((d.gain_final > 1e-9) & (d.p_holm < .05)).sum()), int(d.performant.sum())]
        tot = [x + y for x, y in zip(tot, v)]
        lig.append([a, b] + [str(x) for x in v] + [pval(d.p_holm.min())])
    lig.append([f"<b>Total</b>", ""] + [f"<b>{x}</b>" for x in tot] + [""])
    return tableau(lig, [tr("Groupe de modèles", "Group of models"), tr("Cible", "Target"), tr("Testés", "Tested"), tr("Gain positif depuis 2022", "Positive gain since 2022"), tr("… et significatif après correction", "… and significant after correction"), tr("Réussite complète", "Full success"), tr("Plus petite p corrigée", "Smallest adjusted p")], {2, 3, 4, 5, 6})


def tab_dev_final() -> HTML:
    d = decisions().query("cible == 'volatilite' and gain_final > 0 and modele != 'lasso_ols'").sort_values("p_holm").head(6)
    return tableau([[nom(r.modele), seances(r.horizon), pc(r.gain_final, 1, True), pval(r.p), pval(r.p_holm), pc(r.gain_developpement_min, 1, True)] for r in d.itertuples()],
                   [tr("Modèle", "Model"), "Horizon", tr("Gain depuis 2022", "Gain since 2022"), tr("p brute", "Raw p"), tr("p corrigée", "Adjusted p"), tr("Gain avant 2022", "Gain before 2022")], {2, 3, 4, 5})


def tab_crises() -> HTML:
    m = lire("v2_phase4_modeles").query("cible == 'volatilite' and horizon == 20").pivot_table(index="modele", columns="episode", values="gain_vs_reference")
    k = ["2016-2017", "2020-2021", "2023-2025"]
    return tableau([[nom(x)] + [pc(m.loc[x, e], 0, True) for e in k] for x in ("har_rv", "har_rv_x", "garch", "egarch", "melange", "lasso_ols")], [tr("Modèle", "Model")] + [ep(e) for e in k], {1, 2, 3})


def tab_mcs() -> HTML:
    t = lire("v2_phase2_mcs").query("cible == 'volatilite'").pivot_table(index="modele", columns="horizon", values="retenu", aggfunc="first")
    ms = ["har_rv_x", "garch", "egarch", "har_rv", "har", "volatilite_passee", "lasso_ols", "moyenne"]
    return tableau([[nom(m)] + [tr("gardé", "kept") if t.loc[m, h] else "–" for h in (5, 20, 60, 120)] for m in ms], [tr("Modèle", "Model")] + [seances(h) for h in (5, 20, 60, 120)])
