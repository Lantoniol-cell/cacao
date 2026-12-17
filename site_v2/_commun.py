"""Elements communs aux pages du site : chemins, palette, mise en forme Plotly et tableaux."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from IPython.display import HTML

RACINE = Path("..").resolve()
METRIQUES = RACINE / "outputs" / "metriques"
DATASET = RACINE / "data" / "processed" / "dataset_quotidien.parquet"

# Palette categorielle validee (ordre fixe), encre et surface claires.
SERIE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
ENCRE, ENCRE_2, MUET = "#0b0b0b", "#52514e", "#898781"
GRILLE, AXE, SURFACE = "#e1e0d9", "#c3c2b7", "#fcfcfb"
DIVERGENT = [[0, "#1c5cab"], [0.5, "#f0efec"], [1, "#e34948"]]
SEQUENTIEL = [[0, "#f0efec"], [0.35, "#9ec5f4"], [0.7, "#3987e5"], [1, "#104281"]]

FAMILLES = {"climat": "Climat", "geopolitique": "Géopolitique", "biodiversite": "Biodiversité",
            "couts_production": "Coûts de production", "production_offre": "Production / offre",
            "marche_finance": "Marché et finance", "investisseurs_biais": "Investisseurs et biais",
            "demande_substituts": "Demande et substituts"}

pio.templates["cacao"] = go.layout.Template(layout=go.Layout(
    font=dict(family='system-ui, -apple-system, "Segoe UI", sans-serif', size=13, color=ENCRE_2),
    # Titre en haut, legende juste au-dessus du graphique : une marge haute de 100 px laisse
    # la place a une legende sur deux lignes sans chevaucher le titre.
    title=dict(font=dict(size=16, color=ENCRE), x=0, xanchor="left", y=0.98, yanchor="top"),
    paper_bgcolor=SURFACE, plot_bgcolor=SURFACE, colorway=SERIE, separators=", ",
    xaxis=dict(gridcolor=GRILLE, linecolor=AXE, zerolinecolor=AXE, tickfont=dict(color=MUET)),
    yaxis=dict(gridcolor=GRILLE, linecolor=AXE, zerolinecolor=AXE, tickfont=dict(color=MUET)),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
    hoverlabel=dict(bgcolor="white", font_color=ENCRE, bordercolor=AXE),
    margin=dict(l=60, r=20, t=100, b=50)))
pio.templates.default = "cacao"


def tableau(df: pd.DataFrame, decimales: int = 3) -> HTML:
    """Tableau HTML simple, nombres arrondis, sans index."""
    return HTML(df.round(decimales).to_html(index=False, classes="table table-sm table-striped", border=0,
                                            na_rep="", justify="left"))


def lire(nom: str) -> pd.DataFrame:
    return pd.read_csv(METRIQUES / nom)


def tuiles(elements: list[tuple[str, str]]) -> HTML:
    """Rangee de chiffres cles : (valeur, libelle). Texte en encre, pas en couleur de serie."""
    cases = "".join(
        f'<div style="flex:1 1 150px;border:1px solid {GRILLE};border-radius:8px;padding:12px 14px;background:{SURFACE}">'
        f'<div style="font-size:1.7rem;font-weight:600;color:{ENCRE};line-height:1.1">{v}</div>'
        f'<div style="font-size:0.85rem;color:{ENCRE_2};margin-top:4px">{l}</div></div>'
        for v, l in elements)
    return HTML(f'<div style="display:flex;flex-wrap:wrap;gap:10px;margin:0.5rem 0 1.2rem">{cases}</div>')


def graphique_prix(titre: str, crise: str, unite: str = "$/t") -> go.Figure:
    """Prix de cloture CC=F (Yahoo) sur tout l'echantillon, crise 2024-2026 grisee."""
    d = pd.read_parquet(DATASET, columns=["cacao_close"]).dropna()
    fig = go.Figure()
    fig.add_vrect(x0=pd.Timestamp("2024-01-01"), x1=d.index[-1], fillcolor=GRILLE, opacity=0.5, line_width=0,
                  annotation_text=crise, annotation_position="top left", annotation_font_color=MUET)
    fig.add_scatter(x=d.index, y=d["cacao_close"], mode="lines", line=dict(width=2, color=SERIE[0]),
                    name="CC=F", hovertemplate="%{x|%d/%m/%Y}<br>%{y:,.0f} " + unite + "<extra></extra>")
    fig.update_layout(title=titre, showlegend=False, height=340, margin=dict(t=50),
                      yaxis=dict(title=unite, rangemode="tozero", tickformat=",.0f"), hovermode="x")
    return fig


# ---- Page "Strategies et courbe" (points 15 a 18) : resultats calcules a partir de Bloomberg.
# Seuls des resultats agreges sont affiches ; aucune donnee brute sous licence n'est publiee.
STRATEGIES_ORDRE = ["R1", "T20", "T60", "T120", "T250", "TC", "C1", "TC+C1", "L-NY"]


def strategies_sharpe(lab: dict) -> pd.DataFrame:
    """Sharpe net 2006-2026, taille HAR, couts de base : une ligne par strategie."""
    r = lire("pt15_resultats.csv").query("taille == 'har' and couts == 'base' and periode == 'ensemble'")
    t = r.pivot_table(index="strategie", columns=["marche", "stop"], values="sharpe")
    out = pd.DataFrame(index=[s for s in STRATEGIES_ORDRE if s in t.index])
    for (m, s), nom in lab["colonnes"].items():
        out[nom] = t[(m, s)] if (m, s) in t.columns else float("nan")
    out.insert(0, lab["strategie"], [lab["noms"][s] for s in out.index])
    return out.round(2)


def figure_periodes(lab: dict) -> go.Figure:
    """Sharpe en periode calme et en crise, par strategie, New York et Londres (sans stop)."""
    from plotly.subplots import make_subplots
    r = lire("pt15_resultats.csv").query("taille == 'har' and couts == 'base' and stop == 'sans' and periode != 'ensemble'")
    fig = make_subplots(rows=1, cols=2, subplot_titles=lab["marches"], shared_yaxes=True, horizontal_spacing=0.06)
    for j, m in enumerate(("ny", "ldn")):
        d = r[r["marche"] == m]
        for k, per in enumerate(("calme", "crise")):
            x = d[d["periode"] == per].set_index("strategie").reindex([s for s in STRATEGIES_ORDRE if s in d["strategie"].values])
            fig.add_bar(x=x.index, y=x["sharpe"], name=lab["periodes"][per], marker_color=SERIE[k],
                        showlegend=(j == 0), row=1, col=j + 1,
                        hovertemplate="%{x} : %{y:.2f}<extra>" + lab["periodes"][per] + "</extra>")
    fig.update_layout(title=lab["titre"], barmode="group", height=400, bargap=0.25, bargroupgap=0.08,
                      legend=dict(orientation="h", yanchor="top", y=-0.12, x=0), margin=dict(t=70, b=80))
    fig.update_yaxes(title_text="Sharpe", row=1, col=1, zeroline=True)
    return fig


def courbe_tableau(lab: dict) -> pd.DataFrame:
    c = lire("courbe_benchmark.csv").query("cible == 'bloomberg' and periode == '2010-2026'")
    out = pd.DataFrame({
        lab["marche"]: c["marche"].map(lab["noms_marches"]),
        lab["horizon"]: c["horizon"],
        lab["ratio"]: c["ratio_rmse"].round(3),
        lab["ic"]: [f"[{a:+.4f} ; {b:+.4f}]" for a, b in zip(c["ic99_bas_ecart_rmse"], c["ic99_haut_ecart_rmse"])],
        lab["biais"]: (100 * c["biais_moyen"]).round(1),
        lab["sens"]: (100 * c["sens_justes"]).round(0),
        lab["meilleure"]: c["courbe_meilleure"].astype(str).map({"True": lab["oui"], "False": lab["non"]}),
    })
    return out


def figure_echeances(lab: dict) -> go.Figure:
    """Ratio de RMSE courbe / marche aleatoire, selon qu'une echeance tombe ou non entre t et t+h."""
    d = lire("courbe_decomposition_echeances.csv").query("horizon <= 20")
    fig = go.Figure()
    for k, (f, nom) in enumerate(lab["fenetres"].items()):
        for m, sym in (("ny", "circle"), ("ldn", "diamond")):
            x = d[(d["fenetre"] == f) & (d["marche"] == m)]
            fig.add_scatter(x=x["horizon"].astype(str), y=x["ratio_rmse"], mode="markers+lines",
                            marker=dict(size=10, symbol=sym, color=SERIE[k], line=dict(width=2, color=SURFACE)),
                            line=dict(width=2, color=SERIE[k], dash="solid" if m == "ny" else "dot"),
                            name=f"{nom} ({lab['noms_marches'][m]})",
                            hovertemplate="h = %{x}<br>%{y:.3f}<extra>" + f"{nom} ({lab['noms_marches'][m]})" + "</extra>")
    fig.add_hline(y=1, line=dict(color=MUET, width=1, dash="dash"))
    fig.update_layout(title=lab["titre"], height=420, xaxis=dict(title=lab["axe_x"], type="category"),
                      yaxis=dict(title=lab["axe_y"], range=[0, 1.1]), margin=dict(t=60, b=130),
                      legend=dict(orientation="h", yanchor="top", y=-0.22, x=0))
    return fig
