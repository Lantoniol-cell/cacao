"""V2, phase 4 (protocole, point 24) : evenements dates, publications ICCO et quatre episodes.

Sorties : outputs/metriques/v2_phase4_{evenements,icco_tests,episodes,modeles,soldes}.csv
          data/processed/v2_phase4_{evenements,icco}_complet.csv (hors depot)
Usage : PYTHONPATH=src .venv/Scripts/python.exe scripts/61_phase4_evenements.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from cacao.evenements import (ordinaires, p_moyenne_absolue, p_placebo, rapport_volatilite, reaction, seance_zero,
                              spearman_permutation)
from cacao.lasso import holm
from cacao.pit import aligner

ROOT = Path(__file__).resolve().parents[1]
OUT, PROC = ROOT / "outputs/metriques", ROOT / "data/processed"
EPISODES = {"2008-2009": (2008, 2009), "2016-2017": (2016, 2017), "2020-2021": (2020, 2021), "2023-2025": (2023, 2025),
            "2005-2026": (2005, 2026)}


def serie(n: pd.DataFrame, bourse: str) -> pd.Series:
    return np.log1p(n[n["bourse"] == bourse]["rendement"]).dropna()


def editions() -> pd.DataFrame:
    d = pd.read_csv(ROOT / "data/interim/icco_bilans_editions.csv", parse_dates=["mis_en_ligne", "date_imprimee"])
    ecart = (d["mis_en_ligne"] - d["date_imprimee"]).dt.days.abs()
    d["date"] = d[["mis_en_ligne", "date_imprimee"]].min(axis=1)
    d["retenue"] = d["production_1"].notna() & ~(ecart > 3)
    # meme campagne que l'edition precedente : la colonne 2 rappelle l'estimation precedente
    d["revision"] = np.where(d["colonne_precedente"] == 1, (d["solde_3"] - d["solde_2"]) / d["broyages_3"] * 100, np.nan)
    return d


def main() -> None:
    n = pd.read_parquet(PROC / "bbg_serie_negociable.parquet")
    ny, ldn = serie(n, "ny"), serie(n, "ldn")
    ev = pd.read_csv(ROOT / "config/evenements_v2.csv")
    ic = editions()
    tous = [(d, bool(a)) for d, a in zip(ev["date"], ev["apres_cloture"])] + [(d, False) for d in ic["date"]]

    R = {}
    for nom, r in {"ny": ny, "ldn": ldn}.items():
        libre = ordinaires(len(r), [seance_zero(r.index, *t) for t in tous])
        R[nom] = {"r": r, "libre": libre, "z1": reaction(r, 1), "z3": reaction(r, 3), "vol": rapport_volatilite(r)}

    t = ev[ev["teste"] == 1].copy()
    for nom, x in R.items():
        i = [seance_zero(x["r"].index, d, bool(a)) for d, a in zip(t["date"], t["apres_cloture"])]
        v = x["r"].to_numpy()
        t[f"rendement_0_1_{nom}"] = [v[k:k + 2].sum() for k in i]
        t[f"z_{nom}"] = x["z1"].to_numpy()[i]
        t[f"p_{nom}"] = [p_placebo(z, x["z1"].to_numpy()[x["libre"]]) for z in t[f"z_{nom}"]]
        if nom == "ny":
            t["seance_0"] = x["r"].index[i].date
            t["avant_5"] = [v[k - 5:k].sum() for k in i]
            t["apres_0_20"] = [v[k:k + 21].sum() for k in i]
            t["log_rapport_vol"] = x["vol"].to_numpy()[i]
            t["p_vol"] = [p_placebo(z, x["vol"].to_numpy()[x["libre"]]) for z in t["log_rapport_vol"]]
    for c in ("p_ny", "p_vol", "p_ldn"):
        t[c + "_holm"] = holm(t[c])
    # Rendements derives de Bloomberg : version complete hors depot, scores reduits seulement dans outputs/.
    t.to_csv(PROC / "v2_phase4_evenements_complet.csv", index=False)
    t.drop(columns=[c for c in t if c.startswith("rendement_") or c in ("avant_5", "apres_0_20")]).to_csv(OUT / "v2_phase4_evenements.csv", index=False)

    ic = ic[ic["retenue"]].copy()
    tests = []
    for nom, x in R.items():
        i = [seance_zero(x["r"].index, d) for d in ic["date"]]
        ic[f"z_{nom}"] = x["z3"].to_numpy()[i]
        ic[f"rendement_0_3_{nom}"] = [x["r"].to_numpy()[k:k + 4].sum() for k in i]
        z = ic.dropna(subset=["revision"])
        ref = x["z3"].to_numpy()[x["libre"]]
        rho, p = spearman_permutation(z["revision"].to_numpy(), z[f"z_{nom}"].to_numpy())
        tests += [{"bourse": nom, "test": "reaction absolue moyenne", "n": len(ic), "valeur": ic[f"z_{nom}"].abs().mean(),
                   "reference": np.nanmean(np.abs(ref)), "p": p_moyenne_absolue(ic[f"z_{nom}"].to_numpy(), ref)},
                  {"bourse": nom, "test": "rang revision / reaction", "n": len(z), "valeur": rho, "reference": 0, "p": p}]
    T = pd.DataFrame(tests)
    T["p_holm"] = T.groupby("bourse")["p"].transform(lambda p: holm(p))
    T.to_csv(OUT / "v2_phase4_icco_tests.csv", index=False)
    ic[["titre", "date", "campagne", "solde_2", "solde_3", "revision", "rendement_0_3_ny", "z_ny", "z_ldn"]].to_csv(PROC / "v2_phase4_icco_complet.csv", index=False)

    g = pd.read_parquet(PROC / "bbg_generiques.parquet").query("bourse == 'ny'").pivot_table(index="date", columns="rang", values="PX_LAST")
    pente = np.log(g[3] / g[1])
    pit = pd.read_parquet(PROC / "v2_point_in_time.parquet")
    fonds = aligner(pit[pit["serie"] == "CFTC_NET_FONDS"], ny.index, 60)["CFTC_NET_FONDS"]
    P = pd.read_parquet(PROC / "v2_phase3_predictions.parquet").query("serie == 'CC=F'")
    E, M = [], []
    for nom, (a, b) in EPISODES.items():
        x = ny[(ny.index.year >= a) & (ny.index.year <= b)]
        c = np.r_[0, x.cumsum()]
        f = lambda s: s[(s.index.year >= a) & (s.index.year <= b)].mean()
        E.append({"episode": nom, "seances": len(x), "rendement": np.expm1(c[-1]), "plus_forte_baisse": np.expm1((c - np.maximum.accumulate(c)).min()),
                  "plus_forte_hausse": np.expm1((c - np.minimum.accumulate(c)).max()), "volatilite": x.std() * np.sqrt(252),
                  "pente_3_1": f(pente), "fonds_net": f(fonds)})
        for (cible, h), q in P[P["date"].dt.year.between(a, b)].groupby(["cible", "horizon"]):
            bench = ["marche_aleatoire", "moyenne"] if cible == "rendement" else ["har", "volatilite_passee"]
            noms = ["ar", "arx", "ms_ar", "lasso_ols"] if cible == "rendement" else ["har_rv", "har_rv_x", "garch", "egarch", "melange", "har_regimes", "ms_volatilite", "lasso_ols"]
            if len(q) < 100:
                continue
            for m in bench + noms:
                M.append({"episode": nom, "cible": cible, "horizon": h, "modele": m, "n": len(q), "rmse": np.sqrt(((q["obs"] - q[m]) ** 2).mean()),
                          "gain_vs_reference": 1 - ((q["obs"] - q[m]) ** 2).sum() / ((q["obs"] - q[bench[0]]) ** 2).sum()})
    E, M = pd.DataFrame(E), pd.DataFrame(M)
    # derniere estimation publiee du solde de chaque campagne (milliers de tonnes), pour decrire les episodes
    S = editions().dropna(subset=["solde_3"]).sort_values("mis_en_ligne").groupby("campagne").agg(
        solde=("solde_3", "last"), broyages=("broyages_3", "last"), publiee=("mis_en_ligne", "last"))
    S["solde_pct_broyages"] = S["solde"] / S["broyages"] * 100
    S.to_csv(OUT / "v2_phase4_soldes.csv")
    print(S.round(1).to_string())
    E.to_csv(OUT / "v2_phase4_episodes.csv", index=False)
    M.to_csv(OUT / "v2_phase4_modeles.csv", index=False)
    pd.set_option("display.width", 250)
    print(t.drop(columns=["source", "url", "verification", "motif_exclusion", "teste", "apres_cloture", "pays"]).assign(evenement=t["evenement"].str[:38]).round(4).to_string())
    print(T.round(4).to_string(), "\n", E.round(3).to_string())
    print("ordinaires", {k: int(np.isfinite(v["z1"].to_numpy()[v["libre"]]).sum()) for k, v in R.items()})
    print(M.pivot_table(index=["cible", "horizon", "modele"], columns="episode", values="gain_vs_reference").round(3).to_string())


if __name__ == "__main__":
    main()
