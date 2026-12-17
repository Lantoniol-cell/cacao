"""Composants du site (FR et EN) : libelles, tableaux et graphiques. Tous les chiffres viennent de outputs/metriques."""
import re
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from IPython.display import HTML

RACINE = Path(__file__).resolve().parents[1]
MET = RACINE / "outputs/metriques"
BRUN, BLEU, GRIS, GRIS_CLAIR, ENCRE, ENCRE2, GRILLE = "#9a5528", "#2f6f9f", "#8b857b", "#cfc9be", "#22201d", "#5f5a52", "#ebe7e0"
LANG = "fr"
PLOTLY_CHARGE = False  # la bibliotheque n'est chargee qu'une fois par page


def langue(l: str) -> None:
    global LANG
    LANG = l


def tr(fr, en):
    return fr if LANG == "fr" else en


def lire(nom: str) -> pd.DataFrame:
    return pd.read_csv(MET / f"{nom}.csv")


def nb(x, d=2, signe=False) -> str:
    if x is None or not np.isfinite(x):
        return "–"
    s = f"{x:{'+' if signe else ''},.{d}f}"
    if float(s.replace(",", "")) == 0:
        s = s.lstrip("+-")
    s = s.replace("-", "−")
    return s if LANG == "en" else s.replace(",", " ").replace(".", ",")


def pc(x, d=0, signe=False) -> str:
    return "–" if not np.isfinite(x) else nb(100 * x, d, signe) + tr(" %", "%")


def txt(s: str):
    """Valeur dans une phrase : sans cela, Quarto affiche l'espace insecable sous forme de code."""
    from IPython.display import Markdown
    return Markdown(s)


def pval(p) -> str:
    return "–" if not np.isfinite(p) else (tr("< 0,001", "< 0.001") if p < .001 else nb(p, 3))


# --- Libelles -------------------------------------------------------------------------------------------------
FAM = {"climat": ("Climat", "Climate"), "geopolitique": ("Géopolitique", "Geopolitics"),
       "biodiversite": ("Biodiversité", "Biodiversity"), "couts_production": ("Coûts de production", "Production costs"),
       "production_offre": ("Production et offre", "Production and supply"),
       "marche_finance": ("Marchés et finance", "Markets and finance"),
       "investisseurs_biais": ("Investisseurs et biais", "Investors and biases"),
       "demande_substituts": ("Demande et substituts", "Demand and substitutes")}
PAYS = {"BRA": ("Brésil", "Brazil"), "CIV": ("Côte d’Ivoire", "Côte d’Ivoire"), "CMR": ("Cameroun", "Cameroon"),
        "DOM": ("Rép. dominicaine", "Dominican Rep."), "ECU": ("Équateur", "Ecuador"), "GHA": ("Ghana", "Ghana"),
        "IDN": ("Indonésie", "Indonesia"), "NGA": ("Nigeria", "Nigeria"), "PER": ("Pérou", "Peru"),
        "MONDE": ("moyenne mondiale", "world average")}
BRUTS = {
    "dx_y_nyb": ("Indice dollar", "US dollar index"), "ng_f": ("Gaz naturel", "Natural gas"), "cl_f": ("Pétrole", "Crude oil"),
    "eurusd_x": ("Euro / dollar", "Euro / dollar"), "ghs_x": ("Dollar / cedi ghanéen", "Dollar / Ghanaian cedi"),
    "idr_x": ("Dollar / roupie indonésienne", "Dollar / Indonesian rupiah"), "ngn_x": ("Dollar / naira", "Dollar / naira"),
    "brl_x": ("Dollar / réal", "Dollar / Brazilian real"), "pen_x": ("Dollar / sol péruvien", "Dollar / Peruvian sol"),
    "barn_sw": ("Action Barry Callebaut", "Barry Callebaut share"), "hsy": ("Action Hershey", "Hershey share"),
    "mdlz": ("Action Mondelez", "Mondelez share"), "nesn_sw": ("Action Nestlé", "Nestlé share"),
    "lisn_sw": ("Action Lindt (nominative)", "Lindt registered share"), "lisp_sw": ("Action Lindt (bon de participation)", "Lindt participation share"),
    "tnx": ("Taux américain 10 ans", "US 10-year yield"), "irx": ("Taux américain 3 mois", "US 3-month yield"),
    "PRIX_UREE": ("Prix de l’urée", "Urea price"), "PRIX_DAP": ("Prix du phosphate DAP", "DAP fertiliser price"),
    "PRIX_TSP": ("Prix du superphosphate TSP", "TSP fertiliser price"), "PRIX_POTASSE": ("Prix de la potasse", "Potash price"),
    "PRIX_SUCRE": ("Prix du sucre", "Sugar price"), "PRIX_HUILE_PALME": ("Prix de l’huile de palme", "Palm oil price"),
    "PRIX_CAFE_ROBUSTA": ("Prix du café robusta", "Robusta coffee price"),
    "NASA_T2M": ("Température", "Temperature"), "NASA_T2M_MAX": ("Température maximale", "Maximum temperature"),
    "NASA_T2M_MIN": ("Température minimale", "Minimum temperature"), "NASA_RH2M": ("Humidité de l’air", "Air humidity"),
    "NASA_GWETROOT": ("Humidité du sol (racines)", "Root-zone soil moisture"), "NASA_GWETTOP": ("Humidité du sol (surface)", "Surface soil moisture"),
    "NASA_WS2M": ("Vent", "Wind speed"), "NASA_ALLSKY_SFC_SW_DWN": ("Rayonnement solaire", "Solar radiation"),
    "ERA5_ANOM7J": ("Pluie sur 7 jours", "7-day rainfall"), "ERA5_ANOM30J": ("Pluie sur 30 jours", "30-day rainfall"),
    "CHIRPS_ANOM1M": ("Pluie sur 1 mois", "1-month rainfall"), "CHIRPS_ANOM3M": ("Pluie sur 3 mois", "3-month rainfall"),
    "CHIRPS_ANOM6M": ("Pluie sur 6 mois", "6-month rainfall"), "FEUX": ("Incendies", "Fires"),
    "FAO_RENDEMENT": ("Rendement agricole", "Crop yield"), "FAO_PRODUCTION": ("Production de cacao", "Cocoa production"),
    "FAO_PESTICIDES": ("Usage de pesticides", "Pesticide use"), "FAO_AZOTE": ("Usage d’azote", "Nitrogen use"),
    "GDELT_EV_PART": ("Présence dans l’actualité", "Share of world news events"), "GDELT_EV_CONFLIT": ("Part d’événements de conflit", "Share of conflict events"),
    "GDELT_EV_PROTESTATION": ("Part d’événements de protestation", "Share of protest events"),
    "GPR_GPRD": ("Risque géopolitique mondial", "Global geopolitical risk"), "GPR_GPRD_ACT": ("Risque géopolitique (actes)", "Geopolitical risk (acts)"),
    "GPR_GPRD_THREAT": ("Risque géopolitique (menaces)", "Geopolitical risk (threats)"), "GPR_MENSUEL_GPR": ("Risque géopolitique mensuel", "Monthly geopolitical risk"),
    "GPR_MENSUEL_GPRC": ("Risque géopolitique", "Geopolitical risk"),
    "CFTC_INTERET_OUVERT": ("Contrats ouverts", "Open interest"), "CFTC_NET_FONDS": ("Position nette des fonds", "Net position of managed money"),
    "CFTC_NET_NON_COMMERCIAUX": ("Position nette des spéculateurs", "Net position of speculators"),
    "CFTC_NET_COMMERCIAUX": ("Position nette des commerciaux", "Net position of commercials"),
    "CFTC_NET_PRODUCTEURS": ("Position nette des producteurs et négociants", "Net position of producers and merchants"),
    "TRENDS_COCOA": ("Recherches Google « cocoa »", "Google searches for “cocoa”"), "TRENDS_CHOCOLATE": ("Recherches Google « chocolate »", "Google searches for “chocolate”"),
    "TRENDS_COCOA_PRICE": ("Recherches Google « cocoa price »", "Google searches for “cocoa price”"),
    "GDELT_cacao_ton": ("Ton de la presse sur le cacao", "Tone of cocoa news"), "GDELT_cacao_volume": ("Volume de presse sur le cacao", "Volume of cocoa news"),
    "GDELT_cacao_afrique_ton": ("Ton de la presse, cacao africain", "Tone of African cocoa news"),
    "GDELT_cacao_afrique_volume": ("Volume de presse, cacao africain", "Volume of African cocoa news"), "ONI": ("El Niño (indice ONI)", "El Niño (ONI index)"),
}


def libelle(v: str) -> str:
    """Nom lisible d'une variable candidate."""
    if m := re.fullmatch(r"cacao_r(\d+)", v):
        return tr(f"Rendement passé du cacao, {m[1]} séance" + ("s" if m[1] != "1" else ""), f"Past cocoa return, {m[1]} session" + ("s" if m[1] != "1" else ""))
    if m := re.fullmatch(r"cacao_logvol(\d+)", v):
        return tr(f"Volatilité passée du cacao, {m[1]} séances", f"Past cocoa volatility, {m[1]} sessions")
    if v == "cacao_volume_ecart":
        return tr("Volume échangé, écart à l’année passée", "Trading volume vs. past year")
    suite, base = "", v
    if base.startswith("TRENDS_"):
        base, n = base.rsplit("_D", 1)
        suite = tr(f", variation sur {n} mois", f", {n}-month change")
    elif m := re.fullmatch(r"(.+)_(r|d|v)(\d+)", base):
        base, suite = m[1], tr(f", variation sur {m[3]} séances", f", {m[3]}-session change")
    elif m := re.fullmatch(r"(.+)_m20", base):
        base, suite = m[1], tr(", moyenne sur 20 séances", ", 20-session average")
    elif m := re.fullmatch(r"(.+)_a30", base):
        base, suite = m[1], tr(", anomalie", ", anomaly")
    elif m := re.fullmatch(r"(.+)_a", base):
        base, suite = m[1], tr(", variation annuelle", ", annual change")
    elif base.startswith(("ERA5", "CHIRPS")):
        suite = tr(", anomalie", ", anomaly")
    pays = ""
    if (m := re.fullmatch(r"(.+)_(" + "|".join(PAYS) + ")", base)) and m[1] in BRUTS:
        base, pays = m[1], ", " + PAYS[m[2]][LANG == "en"]
    return BRUTS[base][LANG == "en"] + pays + suite if base in BRUTS else v


def famille(f):
    return FAM[f][LANG == "en"]


def cible(c, h=None, court=False):
    if c == "contemporain":
        return tr("Même période, 20 séances", "Same period, 20 sessions")
    n = {"rendement": tr("Rendement", "Return"), "volatilite": tr("Volatilité", "Volatility"), "sens": tr("Sens", "Direction")}[c]
    return n if h is None else f"{n} {h}" + tr(" j" if court else (" séance" if h == 1 else " séances"), " d" if court else (" session" if h == 1 else " sessions"))


# --- HTML -----------------------------------------------------------------------------------------------------
def tableau(lignes: list[list], entetes: list[str], num: set = frozenset()) -> HTML:
    c = lambda i: ' class="n"' if i in num else ""
    t = "".join(f"<th{c(i)}>{e}</th>" for i, e in enumerate(entetes))
    r = "".join("<tr>" + "".join(f"<td{c(i) or (' class=\"court\"' if i == 0 and len(x) < 26 else '')}>{x}</td>" for i, x in enumerate(l)) + "</tr>" for l in lignes)
    return HTML(f'<div class="table-large"><table class="res"><thead><tr>{t}</tr></thead><tbody>{r}</tbody></table></div>')


def chiffres(items: list[tuple[str, str]]) -> HTML:
    return HTML('<div class="chiffres">' + "".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in items) + "</div>")


# --- Graphiques -----------------------------------------------------------------------------------------------
def style(fig: go.Figure, titre: str, hauteur: int = 400, gauche: int = 60, legende: bool = False) -> go.Figure:
    # Le titre est affiche en HTML au-dessus du graphique (voir montrer) : il passe a la ligne tout seul sur mobile.
    fig.update_layout(meta=dict(titre=titre),
                      height=hauteur, margin=dict(l=gauche, r=20, t=40 if legende else 14, b=50),
                      font=dict(family='system-ui, -apple-system, "Segoe UI", sans-serif', size=12.5, color=ENCRE2),
                      paper_bgcolor="#fff", plot_bgcolor="#fff", showlegend=legende, separators=tr(", ", ".,"),
                      legend=dict(orientation="h", x=0, xanchor="left", y=1.01, yanchor="bottom"),
                      hoverlabel=dict(bgcolor="#fff", font_color=ENCRE, bordercolor=GRIS_CLAIR))
    fig.update_xaxes(gridcolor=GRILLE, zeroline=False, linecolor=GRIS_CLAIR)
    fig.update_yaxes(gridcolor=GRILLE, zeroline=False, linecolor=GRIS_CLAIR)
    return fig


def etiqueter(fig: go.Figure, y: list[str], decalage: int = 17) -> go.Figure:
    """Libelles longs au-dessus de chaque ligne plutot qu'a gauche : lisible aussi sur un telephone."""
    fig.update_yaxes(showticklabels=False, showline=False, range=[-.6, len(y) - .25])
    fig.update_layout(margin=dict(l=8, r=12))
    for t in y:
        fig.add_annotation(x=0, xref="paper", y=t, text=t.replace("<br>", " · "), showarrow=False, xanchor="left", yshift=decalage, font=dict(size=12, color=ENCRE), bgcolor="rgba(255,255,255,.8)", borderpad=0)
    return fig


def montrer(fig: go.Figure) -> None:
    from IPython.display import display
    display(HTML(f'<p class="titre-fig">{escape(fig.layout.meta["titre"])}</p>'))
    global PLOTLY_CHARGE
    display(HTML(fig.to_html(full_html=False, include_mathjax=False, include_plotlyjs=False if PLOTLY_CHARGE else "cdn",
                             config=dict(displayModeBar=False, responsive=True))))
    PLOTLY_CHARGE = True


def fig_gains() -> go.Figure:
    """Gain hors echantillon face au benchmark le plus dur, periode finale."""
    d = lire("lasso_decisions")
    d["ordre"] = d["cible"].map({"rendement": 0, "sens": 1, "volatilite": 2})
    d = d.sort_values(["ordre", "horizon"], ascending=False)
    y = [cible(c, h) for c, h in zip(d.cible, d.horizon)]
    BORNE = -1.5
    bas = d.gain_final_ic_bas.clip(lower=BORNE)
    fig = go.Figure()
    fig.add_vline(x=0, line=dict(color=ENCRE, width=1))
    for a, b, yy in zip(bas, d.gain_final_ic_haut, y):
        fig.add_scatter(x=[100 * a, 100 * b], y=[yy, yy], mode="lines", line=dict(color=GRIS_CLAIR, width=5), hoverinfo="skip")
    fig.add_scatter(x=100 * d.gain_final, y=y, mode="markers", marker=dict(size=10, color=BRUN, line=dict(color="#fff", width=2)),
                    customdata=np.column_stack([[pc(a, 1, True) for a in d.gain_final], [pc(a, 1, True) for a in d.gain_final_ic_bas],
                                                [pc(a, 1, True) for a in d.gain_final_ic_haut], [nom_bench(b) for b in d.benchmark_le_plus_dur]]),
                    hovertemplate="%{y}<br>%{customdata[0]} " + tr("face à", "vs.") + " %{customdata[3]}<br>" + tr("IC 95 %", "95% CI") + " : %{customdata[1]} ; %{customdata[2]}<extra></extra>")
    fig.add_annotation(x=0, y=1.0, yref="paper", text=tr("mieux →", "better →"), showarrow=False, xanchor="left", yanchor="bottom", xshift=3, font=dict(size=11.5))
    fig.update_xaxes(range=[100 * BORNE, 40], ticksuffix=tr(" %", "%"), title=tr("Réduction de l’erreur", "Error reduction"))
    return style(fig, tr("Aucun modèle ne fait mieux que son benchmark sur la période finale", "No model beats its benchmark over the final period"), 470, 155).update_layout(margin_t=30)


def nom_bench(b):
    return {"marche_aleatoire": tr("marche aléatoire", "random walk"), "moyenne": tr("moyenne historique", "historical mean"),
            "volatilite_passee": tr("volatilité passée", "past volatility"), "har": "HAR", "frequence": tr("fréquence historique", "historical frequency"),
            "ols": "LASSO + OLS", "lasso": tr("LASSO seul", "LASSO alone"), "logit": "Logistic LASSO"}[b]


def fig_nombre() -> go.Figure:
    p = lire("lasso_plis")
    p = p[p.cible != "sens"]
    t = p.pivot_table(index=["cible", "horizon"], columns="annee", values="n_retenues")
    t = t.sort_index(ascending=[False, False])
    y = [cible(c, h) for c, h in t.index]
    fig = go.Figure(go.Heatmap(z=np.sqrt(t.values), x=t.columns, y=y, text=t.values.astype(int), texttemplate="%{text}", xgap=2, ygap=2,
                               customdata=t.values, colorscale=[[0, "#f6f3ee"], [.35, "#e3c3a9"], [1, BRUN]], showscale=False,
                               hovertemplate="%{y}, %{x} : %{customdata}<extra></extra>"))
    fig.update_xaxes(tickmode="linear", dtick=2, title=tr("Année de test", "Test year"), showgrid=False)
    fig.update_yaxes(showgrid=False)
    return style(fig, tr("Le LASSO ne retient souvent aucune variable, et leur nombre varie d’une année à l’autre", "The LASSO often keeps no variable, and the number changes from year to year"), 400, 150)


def fig_lambda(c, h) -> go.Figure:
    d = lire("lasso_lambda").query("cible == @c and horizon == @h")
    i, u = d[d.choisi].iloc[0], d[d.choisi_1se].iloc[0]
    x = -np.log10(d["lambda"])
    fig = go.Figure()
    fig.add_scatter(x=np.r_[x, x[::-1]], y=np.r_[d.eqm_cv + d.eqm_cv_se, (d.eqm_cv - d.eqm_cv_se)[::-1]], fill="toself", fillcolor="rgba(154,85,40,.12)",
                    line=dict(width=0), hoverinfo="skip")
    fig.add_scatter(x=x, y=d.eqm_cv, mode="lines", line=dict(color=BRUN, width=2), customdata=np.column_stack([d["lambda"], d.n_retenues]),
                    hovertemplate="λ = %{customdata[0]:.4g}<br>" + tr("erreur", "error") + " %{y:.4g}<br>%{customdata[1]} variables<extra></extra>")
    fig.add_scatter(x=[-np.log10(i["lambda"])], y=[i.eqm_cv], mode="markers", marker=dict(size=11, color=BRUN, line=dict(color="#fff", width=2)), hoverinfo="skip")
    fig.add_annotation(x=-np.log10(i["lambda"]), y=i.eqm_cv, text=tr(f"λ choisi : {int(i.n_retenues)} variable{'s' if i.n_retenues > 1 else ''}", f"chosen λ: {int(i.n_retenues)} variable{'s' if i.n_retenues != 1 else ''}"), showarrow=True, arrowcolor=GRIS, ay=-38, ax=45)
    fig.update_xaxes(title=tr("Pénalité λ décroissante (−log₁₀ λ)", "Decreasing penalty λ (−log₁₀ λ)"))
    fig.update_yaxes(title=tr("Erreur quadratique de validation", "Validation squared error"))
    return style(fig, cible(c, h) + tr(" : erreur de validation selon la pénalité", ": validation error by penalty"), 360, 75)


def fig_chemin(c, h) -> go.Figure:
    d = pd.read_csv(MET / "lasso_chemin.csv").query("cible == @c and horizon == @h")
    l0 = lire("lasso_lambda").query("cible == @c and horizon == @h and choisi")["lambda"].iloc[0]
    # Au-dela de la moitie de la grille, des dizaines de variables entrent : on montre les 12 premieres.
    entree = d[d.coef != 0].groupby("variable")["lambda"].max().sort_values(ascending=False)
    grille_ = np.sort(d["lambda"].unique())[::-1][:36]
    fig = go.Figure()
    for k, v in enumerate(entree.index[:12]):
        g = d[(d.variable == v) & d["lambda"].isin(grille_)]
        fort = k < 2
        fig.add_scatter(x=-np.log10(g["lambda"]), y=g.coef, mode="lines", line=dict(color=BRUN if fort else GRIS_CLAIR, width=2.2 if fort else 1.4),
                        name=libelle(v), hovertemplate=libelle(v) + "<br>%{y:.3g}<extra></extra>")
        if fort:
            fig.add_annotation(x=-np.log10(g["lambda"].iloc[-1]), y=g.coef.iloc[-1], text=libelle(v), showarrow=False, xanchor="right", yshift=10 if g.coef.iloc[-1] > 0 else -10, font=dict(size=11, color=ENCRE))
    fig.add_vline(x=-np.log10(l0), line=dict(color=ENCRE, width=1, dash="dot"), annotation_text=tr("λ choisi", "chosen λ"), annotation_font_size=11, annotation_position="top left")
    fig.update_xaxes(title=tr("Pénalité λ décroissante (−log₁₀ λ)", "Decreasing penalty λ (−log₁₀ λ)"))
    fig.update_yaxes(title=tr("Coefficient LASSO", "LASSO coefficient"))
    return style(fig, cible(c, h) + tr(" : les 12 premières variables à entrer", ": the first 12 variables to enter"), 360, 75)


def frequentes(c, n=10) -> pd.DataFrame:
    v = lire("lasso_variables").query("cible == @c and plis_candidate >= 8 and plis_retenue >= 2")
    return v.sort_values(["frequence", "plis_retenue"], ascending=False).head(n)


def fig_frequence(c) -> go.Figure:
    d = frequentes(c, 10).iloc[::-1]
    y = [f"{libelle(v)}<br><span style='color:{GRIS}'>{cible(c, h, True)}</span>" for v, h in zip(d.variable, d.horizon)]
    fig = go.Figure()
    fig.add_bar(x=100 * d.frequence, y=y, orientation="h", marker=dict(color=[BRUN if a else "#d9b79c" for a in d.au_dessus_du_bruit], cornerradius=3), width=.3, name=tr("Fréquence observée", "Observed frequency"),
                customdata=np.column_stack([d.plis_retenue, d.plis_candidate]), hovertemplate=tr("retenue %{customdata[0]} fois sur %{customdata[1]}", "kept %{customdata[0]} times out of %{customdata[1]}") + "<extra></extra>")
    fig.add_scatter(x=100 * d.seuil_bruit, y=y, mode="markers", marker=dict(symbol="line-ns", size=16, line=dict(color=ENCRE, width=2)), name=tr("Seuil de bruit (95 %)", "Noise threshold (95%)"),
                    hovertemplate=tr("seuil de bruit", "noise threshold") + " : %{x:.0f} %<extra></extra>")
    fig.add_vline(x=80, line=dict(color=GRIS, width=1, dash="dot"), annotation_text=tr("stable : 80 %", "stable: 80%"), annotation_font_size=11, annotation_position="bottom left")
    fig.update_xaxes(range=[0, 100], ticksuffix=tr(" %", "%"), title=tr("Part des années où la variable est retenue", "Share of years kept"))
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11.5))
    titre = {"rendement": tr("Rendements : aucune variable n’atteint le seuil de stabilité", "Returns: no variable reaches the stability threshold"),
             "volatilite": tr("Volatilité : une seule variable stable, la volatilité passée sur 60 séances", "Volatility: a single stable variable, past 60-session volatility")}[c]
    return etiqueter(style(fig, titre, 620, 8, True), y)


def familles_taux(c) -> pd.DataFrame:
    f = lire("lasso_familles").query("cible == @c")
    f = f.assign(attendu=f.bruit * f.candidates)
    g = f.groupby("famille").agg(selections=("selections", "sum"), possibles=("possibles", "sum"), attendu=("attendu", "sum"),
                                 candidates=("candidates", "max"), total=("candidates", "sum"), stables=("stables", "sum"), robustes=("robustes", "sum"))
    return g.assign(taux=g.selections / g.possibles, bruit=g.attendu / g.total)


def fig_familles() -> go.Figure:
    from plotly.subplots import make_subplots
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=.06, subplot_titles=[tr("Rendements", "Returns"), tr("Volatilité", "Volatility")])
    ordre = familles_taux("rendement").taux.sort_values().index
    for j, c in enumerate(("rendement", "volatilite"), 1):
        g = familles_taux(c).loc[ordre]
        y = [famille(f) for f in ordre]
        for a, b, yy in zip(g.taux, g.bruit, y):
            fig.add_scatter(x=[100 * a, 100 * b], y=[yy, yy], mode="lines", line=dict(color=GRIS_CLAIR, width=2), showlegend=False, hoverinfo="skip", row=1, col=j)
        for col, coul, nom in (("bruit", GRIS, tr("Cible décalée (bruit)", "Shifted target (noise)")), ("taux", BRUN, tr("Vraie cible", "Actual target"))):
            fig.add_scatter(x=100 * g[col], y=y, mode="markers", marker=dict(size=10, color=coul, line=dict(color="#fff", width=1.5)), name=nom, showlegend=j == 1,
                            hovertemplate="%{y} : %{x:.1f} %<extra>" + nom + "</extra>", row=1, col=j)
    style(fig, tr("« Marchés et finance » est la seule famille au-dessus du bruit, et de peu", "“Markets and finance” is the only family above noise, and only just"), 430, 165, True)
    fig.update_xaxes(ticksuffix=tr(" %", "%"), rangemode="tozero")
    fig.update_layout(legend_y=-.14, legend_yanchor="top", margin=dict(t=32, b=70))
    return fig


def fig_r2() -> go.Figure:
    """Ajustement dans l'echantillon face a la performance hors echantillon (meme reference : la moyenne)."""
    g = lire("lasso_diagnostics").query("inference == 'exploratoire' and cible != 'contemporain'").set_index(["cible", "horizon"])
    m = lire("lasso_metriques").query("modele == 'ols' and periode == 'finale'").set_index(["cible", "horizon"])
    k = [x for x in g.index][::-1]
    y = [cible(*x) for x in k]
    a, b = g.r2.reindex(k), m.r2_hors_ech_vs_moyenne.reindex(k)
    fig = go.Figure()
    for p, q, yy in zip(a, b, y):
        fig.add_scatter(x=[100 * p, 100 * q], y=[yy, yy], mode="lines", line=dict(color=GRIS_CLAIR, width=3), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=100 * a, y=y, mode="markers", marker=dict(size=11, color=BLEU, line=dict(color="#fff", width=2)), name=tr("Dans l’échantillon (R²)", "In sample (R²)"), hovertemplate="%{y} : %{x:.1f} %<extra></extra>")
    fig.add_scatter(x=100 * b, y=y, mode="markers", marker=dict(size=11, color=BRUN, line=dict(color="#fff", width=2)), name=tr("Hors échantillon, 2022-2026", "Out of sample, 2022–2026"), hovertemplate="%{y} : %{x:.1f} %<extra></extra>")
    fig.add_vline(x=0, line=dict(color=ENCRE, width=1))
    fig.update_xaxes(ticksuffix=tr(" %", "%"), title=tr("Variance expliquée, face à la moyenne", "Variance explained, vs. the mean"))
    return style(fig, tr("À 120 séances, un bon ajustement passé devient une mauvaise prévision des rendements", "At 120 sessions, a good past fit turns into a poor return forecast"), 420, 150, True)


def fig_coefficients(selection: pd.DataFrame, titre: str, unite: str) -> go.Figure:
    d = selection.iloc[::-1]
    y = [libelle(v) + (f"<br><span style='color:{GRIS}'>{cible(c, h, True)}</span>" if c != "contemporain" else "") for v, c, h in zip(d.variable, d.cible, d.horizon)]
    sig = (d.p_bh < .05).to_numpy()
    fig = go.Figure()
    fig.add_vline(x=0, line=dict(color=ENCRE, width=1))
    for a, b, yy, s in zip(d.ic_bas, d.ic_haut, y, sig):
        fig.add_scatter(x=[a, b], y=[yy, yy], mode="lines", line=dict(color=BRUN if s else GRIS_CLAIR, width=3), hoverinfo="skip")
    fig.add_scatter(x=d.ols, y=y, mode="markers", marker=dict(size=10, color=[BRUN if s else GRIS for s in sig], line=dict(color="#fff", width=2)),
                    customdata=[pval(p) for p in d.p_bh], hovertemplate="%{y}<br>%{x:.3f}<br>p = %{customdata}<extra></extra>")
    fig.update_xaxes(title=unite)
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11.5))
    return etiqueter(style(fig, titre, 100 + 50 * len(d), 8), y)


def fig_prix() -> go.Figure:
    d = pd.read_parquet(RACINE / "data/processed/dataset_quotidien.parquet", columns=["cacao_close"])["cacao_close"]
    fig = go.Figure(go.Scatter(x=d.index, y=d, mode="lines", line=dict(color=BRUN, width=1.6), hovertemplate="%{x|%d/%m/%Y}<br>%{y:,.0f} $/t<extra></extra>"))
    fig.add_vrect(x0=pd.Timestamp("2022-01-01"), x1=d.index[-1], fillcolor="#efe9e0", opacity=.7, line_width=0, layer="below")
    for x, t in (("2005-02-01", tr("Entraînement initial", "Initial training")), ("2010-01-01", tr("Développement", "Development")), ("2022-02-01", tr("Période finale", "Final period"))):
        fig.add_annotation(x=pd.Timestamp(x), y=1, yref="paper", text=t, showarrow=False, xanchor="left", yanchor="top", font=dict(size=11.5))
    fig.add_vline(x=pd.Timestamp("2010-01-01"), line=dict(color=GRIS_CLAIR, width=1))
    fig.update_yaxes(title="$/t", rangemode="tozero", tickformat=",.0f")
    return style(fig, tr("La période finale contient la crise de 2024, sans précédent dans l’entraînement", "The final period contains the 2024 crisis, unlike anything in the training data"), 340, 65)


# --- Tableaux des pages ---------------------------------------------------------------------------------------
def tab_performance(c: str) -> HTML:
    m = lire("lasso_metriques").query("cible == @c and periode == 'finale'")
    D = lire("lasso_decisions").query("cible == @c").set_index("horizon")
    refs = {"rendement": ["marche_aleatoire", "moyenne"], "volatilite": ["moyenne", "volatilite_passee", "har"], "sens": ["frequence"]}[c]
    mod, mes = ("logit", "perte_log") if c == "sens" else ("ols", "rmse")
    lignes = []
    for h, g in m.groupby("horizon"):
        g = g.set_index("modele")
        best = g.loc[[mod] + refs, mes].min()
        v = [(f"<b>{nb(x, 4)}</b>" if x <= best + 1e-12 else nb(x, 4)) for x in g.loc[[mod] + refs, mes]]
        l = [tr(f"{h} séance{'s' if h > 1 else ''}", f"{h} session{'s' if h > 1 else ''}")] + v
        if c != "sens":
            l += [nb(g.loc[mod, "mae"], 4)]
        lignes.append(l + [pc(D.gain_final[h], 1, True), str(D.fenetres_independantes[h]), tr("Oui", "Yes") if D.performant[h] else tr("Non", "No")])
    tete = [tr("Horizon", "Horizon")] + [nom_bench(b)[0].upper() + nom_bench(b)[1:] for b in [mod] + refs] + ([tr("MAE du modèle", "Model MAE")] if c != "sens" else []) \
        + [tr("Gain face au plus dur", "Gain vs. hardest"), tr("Fenêtres indépendantes", "Independent windows"), tr("Bat les benchmarks ?", "Beats benchmarks?")]
    return tableau(lignes, tete, set(range(1, len(tete) - 1)))


def tab_diagnostics() -> HTML:
    d = lire("lasso_diagnostics")
    d = d[d.k > 0]
    lignes = [[cible(r.cible, None if r.cible == "contemporain" else r.horizon), tr("Exploratoire", "Exploratory") if r.inference == "exploratoire" else tr("Valide", "Valid"),
               str(r.k), nb(r.r2, 3), nb(r.r2_ajuste, 3), nb(r.rmse, 3), nb(r.mae, 3), nb(r.vif_max, 1), nb(r.durbin_watson, 2), str(int(r.ddl))] for r in d.itertuples()]
    return tableau(lignes, [tr("Modèle", "Model"), tr("Inférence", "Inference"), tr("Variables", "Variables"), "R²", tr("R² ajusté", "Adj. R²"), "RMSE", "MAE", tr("VIF max.", "Max VIF"), "Durbin-Watson", tr("Degrés de liberté", "Deg. of freedom")], set(range(2, 10)))


def tab_coefficients(inference: str) -> HTML:
    d = lire("lasso_coefficients").query("inference == @inference")
    d = d.assign(o=d.cible.map({"rendement": 0, "volatilite": 1, "contemporain": 2})).sort_values(["o", "horizon", "p"])
    lignes = [[cible(r.cible, None if r.cible == "contemporain" else r.horizon), libelle(r.variable), famille(r.famille), nb(r.lasso, 4, True), nb(r.ols, 4, True), nb(r.se, 4),
               f"[{nb(r.ic_bas, 3)} ; {nb(r.ic_haut, 3)}]", pval(r.p_bh), nb(r.vif, 1)] for r in d.itertuples()]
    return tableau(lignes, [tr("Modèle", "Model"), "Variable", tr("Famille", "Family"), "LASSO", "OLS", tr("Erreur type", "Std. error"), tr("IC 95 %", "95% CI"), tr("p corrigée", "Adjusted p"), "VIF"], {3, 4, 5, 6, 7, 8})


def tab_robustesse() -> HTML:
    z = lire("lasso_robustesse").query("periode == 'finale'").pivot_table(index=["cible", "horizon"], columns="variante", values="r2_hors_ech")
    k = ["ols", "rob_1se", "rob_glissante", "rob_sans_passe_cacao", "neg_ols"]
    lignes = [[cible(*i)] + [pc(v, 1, True) for v in r[k]] for i, r in z.iterrows()]
    return tableau(lignes, [tr("Modèle", "Model"), tr("Principal", "Main"), tr("Pénalité plus forte (1 écart-type)", "Stronger penalty (1 s.e.)"), tr("Fenêtre de 10 ans", "10-year window"),
                            tr("Sans le passé du cacao", "Without cocoa’s past"), tr("Prix négociables", "Tradable prices")], set(range(1, 6)))


def tab_bruit() -> HTML:
    b = lire("lasso_bruit").sort_values(["cible", "horizon"])
    lignes = [[cible(r.cible, r.horizon), nb(r.retenues_par_pli, 1), nb(r.retenues_par_pli_bruit, 1), str(r.stables_observees), nb(r.stables_bruit_p95, 1)] for r in b.itertuples()]
    return tableau(lignes, [tr("Modèle", "Model"), tr("Variables retenues par an", "Variables kept per year"), tr("… avec cible décalée", "… with shifted target"),
                            tr("Variables stables (≥ 80 %)", "Stable variables (≥ 80%)"), tr("… 95e centile du bruit", "… 95th percentile of noise")], {1, 2, 3, 4})


SENS_ECO = {
    "cacao_logvol60": ("Les périodes agitées durent : un marché nerveux depuis trois mois le reste en général dans les semaines suivantes.",
                       "Turbulence persists: a market that has been nervous for three months usually stays so in the following weeks."),
    "cacao_r20": ("Après une forte hausse sur un mois, le LASSO attend une correction. Compatible avec une réaction excessive, mais l’effet n’aide pas à prévoir.",
                  "After a strong one-month rise, the LASSO expects a correction. Consistent with overreaction, but the effect does not help forecasting."),
    "irx_d60": ("Une hausse des taux courts renchérit le financement des stocks et pèse sur les matières premières en général. Mécanisme plausible, non confirmé ici : sur 2016-2026, l’effet mesuré est nul.",
                "Higher short-term rates raise the cost of financing inventories and weigh on commodities in general. Plausible mechanism, not confirmed here: over 2016–2026, the measured effect is nil."),
    "lisp_sw_r60": ("Une action chocolatière en hausse précéderait un cacao plus cher. Elle peut refléter l’humeur des marchés ; aucun mécanisme direct n’est établi.",
                    "A rising chocolate-maker share would precede dearer cocoa. It may reflect market mood; no direct mechanism is established."),
    "CHIRPS_ANOM6M_GHA": ("Six mois très pluvieux au Ghana précéderaient plus d’agitation : l’humidité favorise la pourriture brune. Mais la fréquence reste sous le seuil de bruit.",
                          "Six very wet months in Ghana would precede more turbulence: humidity favours black pod disease. But the frequency is below the noise threshold."),
}


def tab_interpretation() -> HTML:
    """Variables retenues au moins 5 annees pour une cible continue : regle fixe, pas un choix a la main."""
    v = lire("lasso_variables").query("cible != 'sens' and plis_candidate >= 8 and plis_retenue >= 5").sort_values(["cible", "frequence"], ascending=[True, False])
    lignes = []
    for r in v.itertuples():
        etat = tr("<b>Robuste</b>", "<b>Robust</b>") if r.robuste else (tr("Exploratoire", "Exploratory") if r.au_dessus_du_bruit else tr("Non distinct du bruit", "Not distinct from noise"))
        lignes.append([f"<b>{libelle(r.variable)}</b><br>{famille(r.famille)}", cible(r.cible, r.horizon), f"{pc(r.frequence)} ({tr('bruit', 'noise')} {pc(r.seuil_bruit)})",
                       nb(r.ols_moyen, 3, True), tr("positif", "positive") if r.signe > 0 else tr("négatif", "negative"), pval(r.p_valide_bh), etat])
    return tableau(lignes, [tr("Variable et famille", "Variable and family"), tr("Cible", "Target"), tr("Fréquence de sélection", "Selection frequency"), tr("Coefficient OLS moyen", "Mean OLS coefficient"),
                            tr("Sens du lien", "Direction"), tr("p valide corrigée", "Valid adjusted p"), tr("Niveau de preuve", "Evidence")], {3, 5})


def lectures() -> HTML:
    v = lire("lasso_variables").query("cible != 'sens' and plis_candidate >= 8 and plis_retenue >= 5")
    noms = v.sort_values("frequence", ascending=False).variable.unique()
    return HTML("<ul>" + "".join(f"<li><b>{libelle(x)}.</b> {SENS_ECO[x][LANG == 'en']}</li>" for x in noms) + "</ul>")


def tab_verdict() -> HTML:
    v = lire("lasso_variables").query("cible != 'sens' and plis_candidate >= 8")
    r, o = familles_taux("rendement"), familles_taux("volatilite")
    ordre = (r.taux / r.bruit + o.taux / o.bruit).sort_values(ascending=False).index
    lignes = []
    for f in ordre:
        x = v[(v.famille == f) & (v.plis_retenue > 0)].sort_values("frequence", ascending=False)
        t = x.iloc[0] if len(x) else None
        meilleure = f"{libelle(t.variable)} ({cible(t.cible, t.horizon)}, {pc(t.frequence)})" if t is not None else tr("aucune", "none")
        lignes.append([famille(f), str(r.candidates[f]), f"{pc(r.taux[f], 1)} / {pc(r.bruit[f], 1)}", f"{pc(o.taux[f], 1)} / {pc(o.bruit[f], 1)}", str(int(r.robustes[f] + o.robustes[f])), meilleure])
    return tableau(lignes, [tr("Famille", "Family"), tr("Variables testées", "Variables tested"), tr("Rendements : taux / bruit", "Returns: rate / noise"), tr("Volatilité : taux / bruit", "Volatility: rate / noise"),
                            tr("Résultats robustes", "Robust results"), tr("Variable la plus souvent retenue", "Most frequently kept variable")], {1, 2, 3, 4})


SOURCES = {"climat": ("NASA POWER, ERA5, CHIRPS, NOAA (El Niño)", "NASA POWER, ERA5, CHIRPS, NOAA (El Niño)", "Jour, mois", "Daily, monthly", "3 à 7 jours ; CHIRPS le 25 du mois suivant ; El Niño 45 jours", "3 to 7 days; CHIRPS on the 25th of the next month; El Niño 45 days"),
           "geopolitique": ("Indice GPR (Caldara et Iacoviello), GDELT", "GPR index (Caldara and Iacoviello), GDELT", "Jour, mois", "Daily, monthly", "1 à 10 jours", "1 to 10 days"),
           "biodiversite": ("FAOSTAT, NASA FIRMS (incendies)", "FAOSTAT, NASA FIRMS (fires)", "An, jour", "Annual, daily", "FAOSTAT : 1er janvier N+2 ; incendies 1 jour", "FAOSTAT: 1 January of year N+2; fires 1 day"),
           "couts_production": ("Yahoo Finance, Banque mondiale", "Yahoo Finance, World Bank", "Jour, mois", "Daily, monthly", "Clôture précédente ; prix mensuels 5 jours", "Previous close; monthly prices 5 days"),
           "production_offre": ("FAOSTAT", "FAOSTAT", "An", "Annual", "1er janvier N+2", "1 January of year N+2"),
           "marche_finance": ("Yahoo Finance", "Yahoo Finance", "Jour", "Daily", "Clôture précédente", "Previous close"),
           "investisseurs_biais": ("CFTC, Google Trends, GDELT", "CFTC, Google Trends, GDELT", "Semaine, mois, jour", "Weekly, monthly, daily", "CFTC 3 jours ; Trends 5 jours", "CFTC 3 days; Trends 5 days"),
           "demande_substituts": ("Yahoo Finance, Banque mondiale", "Yahoo Finance, World Bank", "Jour, mois", "Daily, monthly", "Clôture précédente ; prix mensuels 5 jours", "Previous close; monthly prices 5 days")}


def tab_donnees() -> HTML:
    d = pd.read_parquet(RACINE / "data/processed/dataset_quotidien.parquet")
    v = lire("dictionnaire_variables").query("role in ['variable', 'prix_cible']")
    c = lire("lasso_candidates")
    e = LANG == "en"
    lignes = []
    for f in FAM:
        cols = v.loc[v.famille == f, "variable"]
        s = SOURCES[f]
        lignes.append([famille(f), s[e], s[2 + e], s[4 + e], str(len(cols)), str((c.famille == f).sum()), pc(d[cols].isna().mean().mean(), 1)])
    lignes.append([f"<b>{tr('Total', 'Total')}</b>", "", "", "", f"<b>{len(v)}</b>", f"<b>{len(c)}</b>", f"<b>{pc(d[v.variable].isna().mean().mean(), 1)}</b>"])
    return tableau(lignes, [tr("Famille", "Family"), "Sources", tr("Fréquence", "Frequency"), tr("Délai de disponibilité appliqué", "Availability lag applied"), tr("Séries", "Series"), tr("Variables candidates", "Candidate variables"), tr("Valeurs manquantes", "Missing values")], {4, 5, 6})


def dictionnaire() -> HTML:
    import json
    import sys
    v = lire("dictionnaire_variables").query("role in ['variable', 'prix_cible']")
    t = lambda x: x
    if LANG == "en":
        sys.path.insert(0, str(RACINE / "site_en"))
        from _traduction import traduire
        t = traduire
    court = lambda x: t(re.split(r" \(|, | via", str(x))[0])
    c = lire("lasso_candidates").groupby("colonne_brute").size()
    L = [[r.variable, t(r.signification), famille(r.famille), court(r.source), t(r.unite), str(r.premiere_date)[:7] + " – " + str(r.derniere_date)[:7],
          nb(100 * r.completude_dans_periode, 0) + tr(" %", "%"), t(r.decalage), int(c.get(r.variable, 0))] for r in v.itertuples()]
    txt = dict(ph=tr("Rechercher : pluie, Ghana, taux, CFTC…", "Search: rainfall, Ghana, yield, CFTC…"), fam=tr("Toutes les familles", "All families"), src=tr("Toutes les sources", "All sources"),
               res=tr("séries", "series"), prec=tr("Précédent", "Previous"), suiv=tr("Suivant", "Next"))
    tete = "".join(f"<th>{x}</th>" for x in (tr("Série", "Series"), tr("Famille", "Family"), "Source", tr("Unité", "Unit"), tr("Période", "Period"), tr("Complétude", "Completeness"), tr("Délai appliqué", "Lag applied")))
    return HTML(f"""<div class="filtres"><input id="dq" type="search" placeholder="{txt['ph']}" aria-label="{txt['ph']}"><select id="df" aria-label="{txt['fam']}"><option value="">{txt['fam']}</option></select><select id="ds" aria-label="{txt['src']}"><option value="">{txt['src']}</option></select></div>
<div class="table-large"><table class="res"><thead><tr>{tete}</tr></thead><tbody id="db"></tbody></table></div>
<div class="filtres compte"><button class="btn btn-sm btn-outline-secondary" id="dp">{txt['prec']}</button><span id="dc" style="align-self:center"></span><button class="btn btn-sm btn-outline-secondary" id="dn">{txt['suiv']}</button></div>
<script>(function(){{const D={json.dumps(L, ensure_ascii=False).replace("</", "<\\/")},N=12,$=i=>document.getElementById(i);let p=0;
const z=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,''),e=s=>String(s).replace(/[&<>]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;'}}[c]));
[['df',2],['ds',3]].forEach(([i,k])=>[...new Set(D.map(r=>r[k]))].sort().forEach(v=>$(i).add(new Option(v,v))));
function a(){{const q=z($('dq').value).split(" ").filter(Boolean),R=D.filter(r=>q.every(w=>z(r[0]+' '+r[1]+' '+r[3]).includes(w))&&(!$('df').value||r[2]===$('df').value)&&(!$('ds').value||r[3]===$('ds').value));
const M=Math.max(1,Math.ceil(R.length/N));p=Math.min(p,M-1);$('db').innerHTML=R.slice(p*N,p*N+N).map(r=>`<tr><td>${{e(r[1])}}<br><code>${{e(r[0])}}</code></td>`+[2,3,4,5,6,7].map(k=>`<td>${{e(r[k])}}</td>`).join('')+'</tr>').join('');
$('dc').textContent=`${{R.length}} {txt['res']} · ${{p+1}} / ${{M}}`;$('dp').disabled=p===0;$('dn').disabled=p>=M-1;}}
['dq','df','ds'].forEach(i=>$(i).addEventListener('input',()=>{{p=0;a()}}));$('dp').onclick=()=>{{p--;a()}};$('dn').onclick=()=>{{p++;a()}};a();}})();</script>""")


def faits() -> dict:
    """Chiffres cites dans le texte des pages, tous lus dans les sorties du calcul."""
    D, M, V, C = lire("lasso_decisions"), lire("lasso_metriques"), lire("lasso_variables"), lire("lasso_coefficients")
    G = lire("lasso_diagnostics")
    m = M[M.periode == "finale"].set_index(["cible", "horizon", "modele"])
    pc_ = lire("lasso_contemporain_predictions")
    K = C[(C.cible == "contemporain") & (C.inference == "exploratoire")].set_index("variable").loc["CFTC_NET_FONDS_d20"]
    vol = C[(C.cible == "volatilite") & (C.horizon == 5) & (C.inference == "valide")].set_index("variable").loc["cacao_logvol60"]
    v = V[(V.robuste)]
    assert len(v) == 1 and v.iloc[0].variable == "cacao_logvol60" and v.iloc[0].horizon == 5, "Le texte des pages suppose ce resultat"
    assert not D.performant.any(), "Le texte des pages suppose qu'aucun modele n'est performant"
    k = G[(G.inference == "exploratoire") & (G.cible == "rendement") & (G.horizon == 120)].iloc[0]
    R = D[D.cible == "rendement"]
    return dict(n_r=len(R), n_ok_r=int(R.performant.sum()), n_modeles=len(D), n_ok=int(D.performant.sum()), n_cand=len(lire("lasso_candidates")), n_rob=len(v), freq=v.iloc[0].frequence, bruit=v.iloc[0].seuil_bruit,
                har20=m.loc[("volatilite", 20, "har"), "r2_hors_ech_vs_moyenne"], ols20=m.loc[("volatilite", 20, "ols"), "r2_hors_ech_vs_moyenne"],
                effet_vol=float(np.exp(vol.ols) - 1), r2_in=k.r2, k_in=int(k.k), r2_out=m.loc[("rendement", 120, "ols"), "r2_hors_ech_vs_moyenne"],
                cftc=K.ols, cftc_bas=K.ic_bas, cftc_haut=K.ic_haut, r2_cont=1 - ((pc_.obs - pc_.ols) ** 2).sum() / ((pc_.obs - pc_.moyenne) ** 2).sum(),
                sens_sel=int(lire("lasso_plis").query("cible == 'sens' and horizon != 60").n_retenues.sum()))


def tab_groupes() -> HTML:
    T = lire("lasso_groupes_stabilite").query("seuil == 0.7").set_index(["cible", "horizon", "groupe", "fenetre"])
    lignes = []
    for c in ("rendement", "volatilite"):
        assert (T.loc[c].stable.any()) == (c == "volatilite"), "Le texte de la page suppose ce resultat"
        for (_, h, g, _), r in T.xs("croissante", level="fenetre", drop_level=False).loc[[c]].sort_values("frequence", ascending=False).head(3).iterrows():
            x = T.loc[(c, h, g, "glissante")]
            n = f" (+ {r.taille - 1})" if r.taille > 1 else ""
            lignes.append([cible(c, h), libelle(r.membre_principal) + n, f"{pc(r.frequence)} ({pc(r.seuil_bruit)})", f"{pc(x.frequence)} ({pc(x.seuil_bruit)})", tr("Oui", "Yes") if r.stable else tr("Non", "No")])
    return tableau(lignes, [tr("Cible", "Target"), tr("Groupe : variable principale (+ autres membres)", "Group: main variable (+ other members)"), tr("Fenêtres croissantes (bruit)", "Expanding windows (noise)"),
                            tr("Fenêtres glissantes (bruit)", "Rolling windows (noise)"), tr("Stable ?", "Stable?")], {2, 3})


def tab_puissance() -> HTML:
    t = lire("lasso_puissance").pivot(index="r2_vrai", columns="horizon", values="groupe_trouve")
    return tableau([[pc(i)] + [pc(x) for x in r] for i, r in zip(t.index, t.to_numpy())],
                   [tr("R² vrai de l’effet", "True R² of the effect")] + [tr(f"{h} séances", f"{h} sessions") for h in t.columns], {1, 2, 3})
