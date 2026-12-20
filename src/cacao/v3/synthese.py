"""Etape 3 : assemble les donnees affichees par la V3 (sortie/site_donnees.json).

Uniquement des resultats agreges des laboratoires et des donnees publiques (CC=F, ICCO, ECA).
Aucune serie quotidienne derivee de Bloomberg n'est ecrite dans ce fichier.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from cacao.v3.config import LABOS, SORTIE
from cacao.v3.public import prix_publics

L = lambda f: pd.read_csv(LABOS / f)  # noqa: E731


def nettoie(x):
    if isinstance(x, dict):
        return {k: nettoie(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [nettoie(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), 6)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def lignes(df):
    return nettoie(df.to_dict("records"))


# ---------------------------------------------------------------- inventaire des experiences
FAM_LAB = {"arima": "series temporelles", "ets": "series temporelles", "tar": "regimes", "markov": "regimes", "garch": "volatilite (GARCH, HAR)",
           "har_rv": "volatilite (GARCH, HAR)", "ridge": "regression penalisee", "lasso": "regression penalisee", "elastic_net": "regression penalisee",
           "gam": "modele additif", "random_forest": "arbres", "extra_trees": "arbres", "xgboost": "arbres", "lightgbm": "arbres",
           "catboost": "arbres", "svr": "noyaux (SVR)", "lstm": "reseaux de neurones", "gru": "reseaux de neurones", "combinaison": "combinaison"}


def fam_v1(c):
    for k, v in (("gb", "arbres"), ("ridge", "regression penalisee"), ("elastic", "regression penalisee"), ("random", "arbres"),
                 ("ar", "series temporelles"), ("derive", "series temporelles")):
        if c.startswith(k):
            return v
    return "autre"


def inventaire():
    R = []

    def add(**k):
        R.append(k)
    for _, r in L("projet_phase2_comparaisons.csv").iterrows():
        add(programme="Projet principal", etape="Phase 2 (V1) : apprentissage automatique", experience=f"{r.configuration}, h={r.horizon}",
            famille_modele=fam_v1(r.configuration), famille_donnees="prix, marches, meteo, fondamentaux (287 variables)", cible="rendement",
            horizon=int(r.horizon), benchmark="marche aleatoire", metrique="gain RMSE (log prix)", gain=r.gain_rmse_log, p=r.p_value, p_corrigee=None,
            correction="FDR", statut="negatif", note="aucune configuration ne bat la marche aleatoire")
    for _, r in L("projet_pt15_inference.csv").iterrows():
        add(programme="Projet principal", etape="Point 15 : strategies avec couts", experience=f"{r.strategie} {r.marche} {r.taille} stop {r.stop} couts {r.couts}",
            famille_modele="strategie de tendance", famille_donnees="prix NY et Londres", cible="performance de strategie", horizon=None,
            benchmark="achat-conservation (R1)", metrique="ecart de Sharpe", gain=r.ecart_vs_R1, p=r.p_vs_R1, p_corrigee=None, correction="BH",
            statut="negatif", note="aucune strategie retenue")
    for f, et, fam in (("projet_lasso_decisions.csv", "LASSO + OLS (base du site)", None), ("projet_v2_phase2_decisions.csv", "V2 phase 2 : autoregressifs et volatilite", None),
                       ("projet_v2_phase3_decisions.csv", "V2 phase 3 : regimes", "regimes"), ("projet_v2_phase6_decisions.csv", "V2 phase 6 : hybrides", "combinaison")):
        for _, r in L(f).iterrows():
            fm = fam or {"ols": "regression penalisee", "logit": "regression penalisee", "ar": "series temporelles", "arx": "series temporelles"}.get(r.modele, "volatilite (GARCH, HAR)")
            add(programme="Projet principal", etape=et, experience=f"{r.modele}, {r.cible}, h={r.horizon}", famille_modele=fm,
                famille_donnees="prix, marches, meteo, fondamentaux" if r.modele in ("ols", "logit", "arx") else "prix",
                cible=r.cible, horizon=int(r.horizon), benchmark=str(r.benchmark_le_plus_dur).replace("_", " "), metrique="gain d'erreur 2022-2026",
                gain=r.gain_final, p=r.p, p_corrigee=r.p_holm, correction="Holm", statut="retenu" if r.performant else "negatif",
                note="")
    for _, r in L("projet_v2_phase5_decisions.csv").iterrows():
        add(programme="Projet principal", etape="V2 phase 5 : fondamentaux 3-12 mois", experience=f"{r.modele}, {r.horizon_mois} mois", famille_modele="regression",
            famille_donnees="fondamentaux ICCO, stocks, courbe", cible="rendement", horizon=f"{r.horizon_mois} mois", benchmark="marche aleatoire",
            metrique="gain d'erreur 2022-2026", gain=r.gain_final, p=r.p, p_corrigee=r.p_holm, correction="Holm", statut="negatif", note="")
    for _, r in L("projet_v2_phase4_icco_tests.csv").iterrows():
        add(programme="Projet principal", etape="V2 phase 4 : evenements ICCO", experience=f"{r.test} ({r.bourse})", famille_modele="etude d'evenement",
            famille_donnees="publications ICCO", cible="reaction du prix", horizon=1, benchmark="seances ordinaires", metrique="statistique du test",
            gain=r.valeur, p=r.p, p_corrigee=r.p_holm, correction="Holm", statut="negatif", note="pas de reaction particuliere")
    for _, r in L("projet_v2_phase5_revisions.csv").iterrows():
        anc = r.p_holm < .05
        add(programme="Projet principal", etape="V2 phase 5 : revisions ICCO", experience=r.test, famille_modele="correlation de rang",
            famille_donnees="publications ICCO", cible="revision suivante", horizon=None, benchmark="rho = 0", metrique="rho de Spearman",
            gain=r.rho, p=r.p, p_corrigee=r.p_holm, correction="Holm (2 tests)", statut="remplace" if anc else "negatif",
            note="re-teste dans le Risk Engine (P11) : p de Holm 0,055 sur 14 tests, aucun gain hors echantillon" if anc else "")
    lab = L("lab_decisions.csv")
    neg = L("lab_decisions_negociable.csv").set_index(["cible", "horizon", "modele"])["ameliore"]
    for _, r in lab.iterrows():
        conf = bool(neg.get((r.cible, r.horizon, r.modele), False))
        add(programme="Cacao Lab", etape="competition de 17 modeles et une combinaison", experience=f"{r.modele}, {r.cible}, h={r.horizon}",
            famille_modele=FAM_LAB.get(r.modele, "autre"), famille_donnees="prix (haut, bas, cloture), marches lies", cible=r.cible, horizon=int(r.horizon),
            benchmark=str(r.benchmark_le_plus_dur).replace("_", " "), metrique="gain d'erreur 2010-2026", gain=r.gain_2010_2026, p=r.p,
            p_corrigee=r.p_holm, correction="Holm (136 tests)", statut="retenu" if r.ameliore else "negatif",
            note=("confirme sur la serie negociable" if conf else "non confirme sur la serie negociable") if r.ameliore else "")
    for _, r in L("fond_decisions.csv").iterrows():
        add(programme="Cacao Fundamentals", etape="fondamentaux ICCO, ICE, FAOSTAT", experience=f"{r.modele}, h={r.horizon}", famille_modele=FAM_LAB.get(r.modele, "regression"),
            famille_donnees="ICCO, stocks ICE, FAOSTAT", cible="rendement", horizon=int(r.horizon), benchmark="marche aleatoire",
            metrique="gain d'erreur 2012-2026", gain=r.gain_2012_2026, p=r.p, p_corrigee=r.p_holm, correction="Holm (30 tests)", statut="negatif", note="")
    famh = {"H1": ("prevision de recolte", "meteo, satellite", "production"), "H2": ("surprise agricole", "meteo, ICCO", "rendement"),
            "H3": ("derive apres publication", "ICCO", "rendement"), "H4": ("volatilite implicite", "options", "rendement"),
            "H5": ("classifieur selectif", "prix, marches", "sens"), "H6": ("tendance (TSMOM)", "prix", "rendement"),
            "H7": ("moyenne dynamique de modeles (DMA)", "prix, marches", "rendement"), "H8": ("distribution HAR", "prix", "distribution")}
    # benchmarks des hypotheses H2-H8, d'apres cacao-advanced-forecasting/reports/protocole_recherche.md
    BENCH_AVANCE = {"H2": "effet nul", "H3": "effet nul", "H4": "taux de base", "H5": "classe majoritaire", "H6": "taux de base",
                    "H7": "marche aleatoire", "H8": "distribution historique 3 ans"}
    for _, r in L("avance_decisions.csv").iterrows():
        fm, fd, ci = famh[r.hypothese]
        st = {"retenu (robuste)": "retenu", "non robuste": "non robuste"}.get(r.decision, "negatif")
        add(programme="Advanced Forecasting", etape=f"{r.hypothese} : {fm}", experience=r.test, famille_modele=fm, famille_donnees=fd, cible=ci,
            horizon=None if pd.isna(r.horizon) else int(r.horizon), benchmark=r.benchmark_nom if isinstance(r.benchmark_nom, str) else BENCH_AVANCE[r.hypothese],
            metrique=r.metrique, gain=r.gain, p=r.p, p_corrigee=r.p_holm, correction="Holm (27 tests)", statut=st,
            note="benchmark faible (distribution historique) : le Risk Engine montre l'egalite avec GARCH et EWMA" if st == "retenu" else "")
    for _, r in L("risk_decisions.csv").iterrows():
        m = int(r.mission)
        st = "retenu" if r.decision == "retenu" else ("non robuste" if "robuste" in str(r.decision) else "negatif")
        if r.test in ("P13", "P14"):
            st = "non robuste"
        add(programme="Risk Engine", etape={1: "M1 moteur probabiliste", 2: "M2 extremes", 3: "M3 revisions ICCO", 4: "M4 broyages europeens",
                                            5: "M5 Londres-New York"}[m], experience=f"{r.test} : {r.description}",
            famille_modele={1: "distribution (HAR)", 2: "probabilite d'evenement", 3: "correlation de rang", 4: "correlation de rang", 5: "ecart de prix"}[m],
            famille_donnees={1: "prix", 2: "prix (haut, bas)", 3: "ICCO", 4: "ECA", 5: "prix NY et Londres, change"}[m],
            cible={1: "distribution", 2: "evenement extreme", 3: "revision ICCO", 4: "rendement", 5: "rendement"}[m],
            horizon=None if pd.isna(r.horizon) else int(r.horizon), benchmark=str(r.benchmark).replace("_", " "), metrique={1: "gain de CRPS", 2: "gain de Brier"}.get(m, "rho" if m in (3, 4) else "gain d'erreur"),
            gain=r.gain if m in (1, 2, 5) else r.reference, p=r.p, p_corrigee=r.p_holm, correction="Holm (14 tests)", statut=st,
            note={"P7": "bat aussi la persistance (Brier -17 %)", "P13": "tombe sans les fenetres de changement d'echeance",
                  "P14": "tombe sans les fenetres de changement d'echeance", "P11": "reproduit le -0,39 de la V2 ; p de Holm 0,055"}.get(r.test, ""))
    for d, pq in (("Arrivees hebdomadaires aux ports, datees", "payantes, pas de serie publique datee"),
                  ("Consensus d'analystes avant les publications", "enquetes payantes"),
                  ("Surface d'options (strikes, skew)", "ICE payant, quota Bloomberg"),
                  ("Broyages Amerique du Nord et Asie", "archives incompletes"),
                  ("Premieres publications ECA datees", "valeurs revisees seulement"),
                  ("Suivi en temps reel de l'ecart Londres-New York", "plus d'acces Bloomberg depuis le 2026-12-20")):
        add(programme="Inventaire des donnees", etape="non realisable", experience=d, famille_modele="", famille_donnees=d, cible="", horizon=None,
            benchmark="", metrique="", gain=None, p=None, p_corrigee=None, correction="", statut="non realisable", note=pq)
    I = pd.DataFrame(R)
    I["horizon"] = I["horizon"].astype(object).where(I["horizon"].notna(), None)
    return I


# ---------------------------------------------------------------- sections
def moteur():
    s = L("risk_m1_scores.csv")
    k = L("risk_m1_kupiec.csv")
    p = L("risk_m1_pit.csv")
    return {"scores": lignes(s), "kupiec": lignes(k), "pit": lignes(p)}


def p7():
    s = L("risk_m2_scores.csv").query("evenement == 'volhaute20'")
    d = L("risk_m2_decisions.csv").query("test == 'P7'").iloc[0]
    dec = L("risk_decisions.csv").query("test == 'P7'").iloc[0]
    c = L("risk_m2_calibration.csv").query("evenement == 'volhaute20'")
    m = pd.read_parquet(LABOS / "risk_m2_previsions.parquet").query("serie == 'public'")
    h = m[["date", "mot_volhaute20", "pers_volhaute20", "freq3_volhaute20", "obs_volhaute20"]].dropna()
    h = h.set_index("date").resample("W-FRI").last().dropna().reset_index()  # une valeur par semaine (lisibilite)
    h["date"] = h["date"].dt.strftime("%Y-%m-%d")
    return {"scores": lignes(s), "p_holm": dec.p_holm, "p": d.p, "gain": d.gain, "gain_vs_persistance": d.gain_vs_persistance_A2,
            "p_vs_persistance": d.p_vs_persistance_A2, "gain_2012_2021": d.gain_2012_2021, "gain_2022_2026": d.gain_2022_2026,
            "gain_sans_2024_2025": d.gain_sans_2024_2025, "n": int(d.n), "calibration": lignes(c), "historique_public": lignes(h)}


def extremes():
    return {"scores": lignes(L("risk_m2_scores.csv")), "calibration": lignes(L("risk_m2_calibration.csv"))}


def icco():
    e = L("risk_m3_editions.csv")
    e = e[e.rev_solde.notna()].copy()
    cc = prix_publics()["Close"]
    # rendement CC=F (public) entre deux editions, pour le graphique ; le rho officiel (serie negociable) est affiche a part
    dates = pd.to_datetime(L("risk_m3_editions.csv")["date"])
    rend = []
    for i, r in e.iterrows():
        a, b = dates.iloc[i - 1], pd.Timestamp(r.date)
        ia, ib = cc.index.searchsorted(a), cc.index.searchsorted(b)
        rend.append(np.log(cc.iloc[ib - 1] / cc.iloc[ia]) if ib - 1 > ia else np.nan)
    e["rend_cc_f"] = rend
    ok = e.rend_cc_f.notna()
    rho_pub = stats.spearmanr(e.rend_cc_f[ok], e.rev_solde[ok])
    pts = e[["date", "campagne", "rev_production", "rev_broyages", "rev_stocks", "rev_solde", "rend_cc_f"]]
    return {"decisions": lignes(L("risk_m3_decisions.csv")), "descriptif": lignes(L("risk_m3_descriptif.csv")),
            "hors_echantillon": lignes(L("risk_m3_hors_echantillon.csv")), "points": lignes(pts),
            "rho_cc_f": rho_pub.statistic, "p_cc_f": rho_pub.pvalue, "n_cc_f": int(ok.sum()), "v2": lignes(L("projet_v2_phase5_revisions.csv"))}


def eca():
    return {"decision": lignes(L("risk_m4_decisions.csv")), "robustesse": lignes(L("risk_m4_robustesse.csv"))}


def londres():
    return {k: lignes(L(f"risk_m5_{k}.csv")) for k in ("couverture", "cointegration", "correlations", "decisions", "refutation")}


def climat():
    return {k: lignes(L(f"avance_crop_{k}.csv")) for k in ("modeles", "ndvi", "correlations_en_echantillon")} | {
        "transmission": lignes(L("avance_crop_transmission.csv")[["campagne", "date", "surprise", "y20", "y60"]])}


def comparaisons():
    lab = L("lab_decisions.csv")
    return {"lab": lignes(lab[["cible", "horizon", "modele", "benchmark_le_plus_dur", "gain_2010_2026", "gain_2022_2026_min", "p_holm", "ameliore"]]),
            "lasso": lignes(L("projet_lasso_decisions.csv")[["cible", "horizon", "modele", "gain_final", "p_holm"]]),
            "selectif": lignes(L("avance_decisions.csv").query("hypothese == 'H5'")[["test", "horizon", "gain", "p_holm"]])}


def main():
    I = inventaire()
    I.to_csv(SORTIE / "inventaire_experiences.csv", index=False)
    cpt = I[I.statut != "non realisable"]
    chiffres = {"tests": int(len(cpt)), "retenus": int((cpt.statut == "retenu").sum()), "remplaces": int((cpt.statut == "remplace").sum()),
                "non_robustes": int((cpt.statut == "non robuste").sum()), "negatifs": int((cpt.statut == "negatif").sum()),
                "replications_negociables_cacao_lab": 136, "par_programme": cpt.groupby("programme").statut.value_counts().unstack(fill_value=0).reset_index().to_dict("records")}
    D = {"chiffres": nettoie(chiffres), "inventaire": lignes(I), "moteur": moteur(), "p7": p7(), "extremes": extremes(), "icco": icco(),
         "eca": eca(), "londres": londres(), "climat": climat(), "comparaisons": comparaisons()}
    (SORTIE / "site_donnees.json").write_text(json.dumps(nettoie(D), ensure_ascii=False), encoding="utf-8")
    print(json.dumps(D["chiffres"], ensure_ascii=False, default=str)[:900])
    print("rho CC=F", D["icco"]["rho_cc_f"], D["icco"]["n_cc_f"])


if __name__ == "__main__":
    main()
