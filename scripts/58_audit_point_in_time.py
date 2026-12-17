"""Phase 1 de la feuille de route V2 : audit des dates, des manquants, des revisions et du contrat.

Ne modifie ni les bruts ni le dataset de reference. Sorties :
- data/processed/v2_point_in_time.parquet : CFTC, ICCO, ECA datees deux fois (hors depot)
- outputs/metriques/v2_catalogue.csv : une ligne par variable explicative, 6 groupes, delai et nature
- outputs/metriques/v2_delais.csv : une ligne par source, avec la reproduction du dataset
- outputs/metriques/v2_revisions_icco.csv : ecart entre premiere et derniere estimation, par campagne
- outputs/metriques/v2_contrat.csv : effet des roulements (agregats seulement, donnees Bloomberg)

Usage : PYTHONPATH=src .venv/Scripts/python.exe scripts/58_audit_point_in_time.py
"""
import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from cacao.pit import aligner, publication_cftc, table

ROOT = Path(__file__).resolve().parents[1]
MET = ROOT / "outputs/metriques"
sys.path.insert(0, str(ROOT / "scripts"))
s29 = importlib.import_module("29_construire_dataset_meteo")

# prefixe : (groupe V2, source, nature du delai, revisions, statut des valeurs)
SOURCES = {
    "cacao_": ("1 marche du cacao", "Yahoo CC=F", "exact", "non", "telles que publiees"),
    "CFTC_": ("6 geopolitique et investisseurs", "CFTC", "a corriger", "rares, annoncees", "derniere edition"),
    "TRENDS_": ("6 geopolitique et investisseurs", "Google Trends", "hypothese", "oui, echelle recalculee", "derniere edition"),
    "GPR_MENSUEL_": ("6 geopolitique et investisseurs", "GPR mensuel", "hypothese", "possible", "derniere edition"),
    "GPR_": ("6 geopolitique et investisseurs", "GPR quotidien", "observe", "possible", "derniere edition"),
    "GDELT_": ("6 geopolitique et investisseurs", "GDELT", "documente", "non constatee", "archive"),
    "FAO_": ("2 offre physique", "FAOSTAT", "hypothese prudente", "oui", "derniere edition"),
    "PRIX_UREE": ("2 offre physique", "Banque mondiale", "hypothese", "possible", "derniere edition"),
    "PRIX_DAP": ("2 offre physique", "Banque mondiale", "hypothese", "possible", "derniere edition"),
    "PRIX_TSP": ("2 offre physique", "Banque mondiale", "hypothese", "possible", "derniere edition"),
    "PRIX_POTASSE": ("2 offre physique", "Banque mondiale", "hypothese", "possible", "derniere edition"),
    "PRIX_": ("3 demande industrielle", "Banque mondiale", "hypothese", "possible", "derniere edition"),
    "NASA_": ("4 climat", "NASA POWER", "observe", "oui, recent remplace par MERRA-2", "derniere edition"),
    "ERA5_": ("4 climat", "ERA5 (Open-Meteo)", "observe", "possible", "derniere edition"),
    "CHIRPS_": ("4 climat", "CHIRPS", "documente", "possible", "edition finale"),
    "GEFS_": ("4 climat", "NOAA GEFS", "documente", "non", "reprevisions 2005-2019, reel ensuite"),
    "ONI": ("4 climat", "NOAA ONI", "hypothese prudente", "oui", "derniere edition"),
    "FEUX_": ("4 climat", "NASA FIRMS", "hypothese", "oui, archive et non temps reel", "archive"),
    "dx_y_nyb": ("5 marches financiers", "Yahoo", "exact", "non", "telles que publiees"),
    "tnx": ("5 marches financiers", "Yahoo", "exact", "non", "telles que publiees"),
    "irx": ("5 marches financiers", "Yahoo", "exact", "non", "telles que publiees"),
    "cl_f": ("5 marches financiers", "Yahoo", "exact", "non", "telles que publiees"),
    "ng_f": ("5 marches financiers", "Yahoo", "exact", "non", "telles que publiees"),
}
DEVISES = ("eurusd_x", "ghs_x", "idr_x", "ngn_x", "brl_x", "pen_x")
ENTREPRISES = ("barn_sw", "hsy", "mdlz", "nesn_sw", "lisn_sw", "lisp_sw")


def fiche(nom: str) -> tuple:
    if nom in DEVISES:
        return ("5 marches financiers", "Yahoo", "exact", "non", "telles que publiees")
    if nom in ENTREPRISES:
        return ("3 demande industrielle", "Yahoo", "exact", "non", "telles que publiees")
    return next(v for k, v in SOURCES.items() if nom.startswith(k))


def catalogue(d: pd.DataFrame) -> pd.DataFrame:
    v = pd.read_csv(MET / "dictionnaire_variables.csv")
    noms = [n for n, r in zip(v["variable"], v["role"]) if r in ("variable", "prix_cible")]
    lignes = []
    for n in noms:
        s = d[n]
        valide = s.loc[s.first_valid_index():]
        # plus longue suite de seances sans aucune valeur, apres la premiere
        trous = valide.isna().astype(int).groupby(valide.notna().cumsum()).sum().max()
        lignes.append((n, *fiche(n), valide.index[0].date(), s.last_valid_index().date(), round(valide.isna().mean(), 4), int(trous)))
    c = pd.DataFrame(lignes, columns=["variable", "groupe", "source", "nature_delai", "revisions", "valeurs",
                                      "premiere_seance", "derniere_seance", "part_vide_ensuite", "plus_long_trou"])
    return c.merge(v[["variable", "decalage", "frequence_native"]], on="variable")


def tables() -> dict:
    """Series lentes au format point-in-time, avec les delais du dataset actuel."""
    c, p, a, o = s29.positions(), s29.prix_mensuels(), s29.annuels(), s29.oni()
    m = pd.read_excel(ROOT / "data/raw/t5_geopolitique/gpr_mensuel.xls").set_index("month")
    m = m[["GPR", "GPRC_BRA", "GPRC_IDN", "GPRC_PER"]].astype(float).loc["2004":]
    a.index = pd.to_datetime(a.index.astype(str) + "-12-31")
    dispo_fao = pd.to_datetime((a.index.year + s29.RETARD_ANS).astype(str) + "-01-01")
    fin = lambda i, n: i + pd.offsets.MonthEnd(0) + pd.Timedelta(days=n)
    return {
        "CFTC": ([table(c[k], c.index + pd.Timedelta(days=3), f"CFTC_{k}") for k in c], s29.TOLERANCE),
        "Banque mondiale": ([table(p[k], fin(p.index, 5), f"PRIX_{k}") for k in p], s29.TOLERANCE_MOIS),
        "GPR mensuel": ([table(m[k], fin(m.index, 10), f"GPR_MENSUEL_{k}") for k in m], s29.TOLERANCE_MOIS),
        "FAOSTAT": ([table(a[k], dispo_fao, f"FAO_{k}") for k in a], s29.TOLERANCE_AN),
        "NOAA ONI": ([table(pd.Series(o["ONI"].to_numpy(), index=pd.DatetimeIndex(o["disponible_le"]) - pd.Timedelta(days=45)),
                            o["disponible_le"], "ONI")], s29.TOLERANCE_MOIS),
    }


def delais(d: pd.DataFrame) -> pd.DataFrame:
    """Le module point-in-time doit reproduire le dataset quand il recoit les memes delais."""
    lignes = []
    for source, (t, tol) in tables().items():
        a = aligner(pd.concat(t), d.index, tol)
        ecart = (a - d[a.columns]).abs().max().max()
        memes_vides = bool((a.isna() == d[a.columns].isna()).all().all())
        lignes.append((source, a.shape[1], float(ecart), memes_vides))
    return pd.DataFrame(lignes, columns=["source", "series", "ecart_max", "memes_vides"])


def audit_cftc(d: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    c = s29.positions()
    vrai = publication_cftc(c.index)
    t = pd.concat([table(c[k], vrai, f"CFTC_{k}") for k in c])
    # Seance ou le dataset montre un rapport qui n'etait pas encore publie.
    rang = pd.Series(np.arange(len(c), dtype=float), index=c.index)
    suppose = aligner(table(rang, c.index + pd.Timedelta(days=3), "r"), d.index, 10_000)["r"]
    reel = aligner(table(rang, vrai, "r"), d.index, 10_000)["r"]
    avance = suppose > reel
    retard = pd.Series((vrai - c.index).days, index=c.index).loc["2005":]
    annee = avance.groupby(avance.index.year).sum()
    return t, {"seances_en_avance": int(avance.sum()), "part": round(float(avance.mean()), 4),
               "part_2022_2026": round(float(avance.loc["2022":].mean()), 4), "avance_max_rapports": int((suppose - reel).max()),
               "retard_median_j": float(retard.median()), "retard_max_j": int(retard.max()),
               "par_annee": annee[annee > 0].to_dict()}


def icco() -> tuple[pd.DataFrame, pd.DataFrame]:
    b = pd.read_csv(ROOT / "data/interim/icco_bilans_editions.csv", parse_dates=["disponible_le"]).dropna(subset=["production_3"])
    b["observe_le"] = pd.to_datetime("20" + b["campagne"].str[-2:] + "-09-30")
    t = []
    for k in ("production", "broyages", "solde", "stocks", "ratio"):
        # Une prevision est publiee avant la fin de la campagne : on date l'observation de l'edition.
        t.append(pd.DataFrame({"serie": f"ICCO_{k.upper()}", "observe_le": b["disponible_le"], "disponible_le": b["disponible_le"],
                               "valeur": b[f"{k}_3"]}))
    g = b.sort_values("disponible_le").groupby("campagne")
    r = pd.DataFrame({"editions": g.size(), "premiere": g["disponible_le"].first().dt.date, "derniere": g["disponible_le"].last().dt.date})
    for k in ("production", "broyages", "solde", "ratio"):
        r[f"{k}_premiere"], r[f"{k}_derniere"] = g[f"{k}_3"].first(), g[f"{k}_3"].last()
        r[f"{k}_revision"] = (r[f"{k}_derniere"] - r[f"{k}_premiere"]).round(1)
    r["signe_du_solde_change"] = np.sign(r["solde_premiere"]) != np.sign(r["solde_derniere"])
    return pd.concat(t), r[r["editions"] >= 4].reset_index()


def contrat(d: pd.DataFrame) -> pd.DataFrame:
    n = pd.read_parquet(ROOT / "data/processed/bbg_serie_negociable.parquet").query("bourse == 'ny'")
    neg = np.log1p(n["rendement"])
    brut = np.log(d["cacao_close"]).diff()
    j = pd.concat([brut, neg], axis=1, keys=["brut", "neg"], sort=True).dropna()
    # Serie ajustee par difference (methode « Panama ») : variations en $ du contrat detenu, ancrees a la fin.
    delta = n["rendement"] * n["prix_detenu"].shift()  # contrat de la veille, y compris le jour du passage
    diff = n["prix_detenu"].iloc[-1] - delta.fillna(0)[::-1].cumsum()[::-1].shift(-1).fillna(0)
    res = [("rendement 1 j", "seances communes", len(j)), ("rendement 1 j", "correlation", j.corr().iloc[0, 1]),
           ("rendement 1 j", "variance brute / negociable", j["brut"].var() / j["neg"].var()),
           ("cumul", "log brut", j["brut"].sum()), ("cumul", "log negociable", j["neg"].sum()),
           ("cumul 2024", "log brut - negociable", (j["brut"] - j["neg"]).loc["2024"].sum()),
           ("ajustee par difference", "seances a prix negatif ou nul", int((diff.loc[j.index] <= 0).sum())),
           ("ajustee par difference", "derniere annee avec un prix negatif", int(diff.index[diff <= 0].max().year) if (diff <= 0).any() else 0)]
    for h in (5, 20, 60, 120):
        s = j.rolling(h).sum().dropna()
        res += [(f"rendement {h} j", "correlation", s.corr().iloc[0, 1]),
                (f"rendement {h} j", "part de signes opposes", (np.sign(s["brut"]) != np.sign(s["neg"])).mean()),
                (f"rendement {h} j", "ecart-type de la difference", (s["brut"] - s["neg"]).std())]
        v = np.log(j.rolling(h).std()).dropna()
        res += [(f"log-volatilite {h} j", "correlation", v.corr().iloc[0, 1]),
                (f"log-volatilite {h} j", "ecart moyen brut - negociable", (v["brut"] - v["neg"]).mean())]
    return pd.DataFrame(res, columns=["objet", "mesure", "valeur"]).round(4)


def main() -> None:
    d = pd.read_parquet(ROOT / "data/processed/dataset_quotidien.parquet")
    cat = catalogue(d)
    cat.to_csv(MET / "v2_catalogue.csv", index=False)
    print(cat.groupby(["groupe", "source"]).agg(n=("variable", "size"), vide=("part_vide_ensuite", "max"), trou=("plus_long_trou", "max"),
                                                debut=("premiere_seance", "max"), fin=("derniere_seance", "min")).to_string())
    print(cat.groupby("nature_delai").size().to_dict())
    rep = delais(d)
    rep.to_csv(MET / "v2_delais.csv", index=False)
    print(rep.to_string())
    cftc, resume = audit_cftc(d)
    print(resume)
    ic, rev = icco()
    rev.to_csv(MET / "v2_revisions_icco.csv", index=False)
    print(rev[["campagne", "editions", "production_revision", "broyages_revision", "solde_premiere", "solde_derniere",
               "ratio_revision", "signe_du_solde_change"]].to_string())
    print("Revision absolue moyenne :", rev.filter(like="_revision").abs().mean().round(1).to_dict())
    e = pd.read_csv(ROOT / "data/interim/eca_broyages.csv", parse_dates=["fin_trimestre", "disponible_le"])
    eca = table(e.set_index("fin_trimestre")["tonnes"], e["disponible_le"], "ECA_BROYAGES")
    pd.concat([cftc, ic, eca], ignore_index=True).to_parquet(ROOT / "data/processed/v2_point_in_time.parquet")
    k = contrat(d)
    k.to_csv(MET / "v2_contrat.csv", index=False)
    print(k.to_string())


if __name__ == "__main__":
    main()
