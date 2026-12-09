"""Point 18 du protocole : benchmark de la courbe des futures face a la marche aleatoire.

Prevision du prix de tete a t+h par le prix cote a t du contrat qui sera en tete a t+h.
Aucun parametre. Inference identique au point 14.

Entrees : data/processed/bbg_generiques.parquet, bbg_contrats.parquet (scripts/51), data/live/cc_f.parquet
Sorties : outputs/metriques/courbe_benchmark.csv, courbe_controle_tete.csv
Usage : .venv/Scripts/python.exe scripts/53_benchmark_courbe.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data/processed"
MET = ROOT / "outputs/metriques"
HORIZONS = (1, 5, 20, 60, 120)
TIRAGES, GRAINE = 2000, 42
DEBUT, FIN_CALME = pd.Timestamp("2010-01-01"), pd.Timestamp("2023-12-31")


def tete(dates: pd.DatetimeIndex, tab: pd.DataFrame) -> np.ndarray:
    """Contrat de tete : premier contrat dont le dernier jour de cotation est >= la date."""
    t = tab.sort_values("LAST_TRADEABLE_DT")
    ltd = t["LAST_TRADEABLE_DT"].to_numpy()
    codes = t["code"].to_numpy()
    pos = np.searchsorted(ltd, dates.to_numpy(), side="left")
    return np.array([codes[p] if p < len(codes) else None for p in pos], dtype=object)


def bootstrap_rmse(e_c: np.ndarray, e_r: np.ndarray, bloc: int, rng) -> tuple[float, float, float]:
    n = len(e_c)
    k = int(np.ceil(n / bloc))
    starts = rng.integers(0, n - bloc + 1, size=(TIRAGES, k))
    ib = (starts[:, :, None] + np.arange(bloc)).reshape(TIRAGES, -1)[:, :n]
    d = np.sqrt((e_c[ib] ** 2).mean(axis=1)) - np.sqrt((e_r[ib] ** 2).mean(axis=1))
    return np.percentile(d, 0.5), np.percentile(d, 99.5), float(np.mean(d >= 0))


def main() -> None:
    gen = pd.read_parquet(PROC / "bbg_generiques.parquet")
    tab = pd.read_parquet(PROC / "bbg_contrats.parquet")
    ccf = pd.read_parquet(ROOT / "data/live/cc_f.parquet")["Close"]
    ccf.index = pd.to_datetime(ccf.index)
    ccf = ccf[ccf.index < pd.Timestamp("2026-12-08")]
    rng = np.random.default_rng(GRAINE)
    lignes, controle, decompo = [], [], []

    for b in ("ny", "ldn"):
        g = gen[gen["bourse"] == b]
        t_b = tab[tab["bourse"] == b]
        close = g.dropna(subset=["contrat"]).pivot_table(index="date", columns="contrat", values="PX_LAST", aggfunc="first")
        g1 = g[g["rang"] == 1].set_index("date")
        p1 = g1["PX_LAST"].dropna()
        idx = p1.index

        # controle de la regle de tete face au generique Bloomberg (avant toute mesure)
        regle = pd.Series(tete(idx, t_b), index=idx)
        obs = g1["contrat"].reindex(idx)
        ok = obs.notna()
        controle.append({"marche": b, "jours": int(ok.sum()),
                         "accord_regle_generique_pct": round(100 * (regle[ok] == obs[ok]).mean(), 2)})

        cibles = {"bloomberg": p1}
        if b == "ny":
            cibles["yahoo_ccf"] = ccf.dropna()
        for nom_cible, P in cibles.items():
            ix = P.index
            for h in HORIZONS:
                futur = pd.Series(P.to_numpy()[h:], index=ix[:-h])          # P(t+h), h seances plus loin
                r = np.log(futur) - np.log(P.reindex(futur.index))
                dates = futur.index
                cible_date = dates + pd.offsets.BDay(h)
                contrat_futur = tete(pd.DatetimeIndex(cible_date), t_b)
                prix_contrat = np.array([close.at[d, c] if isinstance(c, str) and c in close.columns and d in close.index
                                         else np.nan for d, c in zip(dates, contrat_futur)])
                rhat = np.log(prix_contrat) - np.log(P.reindex(dates).to_numpy())
                echeance = contrat_futur != tete(pd.DatetimeIndex(dates), t_b)   # le contrat de tete change entre t et t+h
                d = pd.DataFrame({"r": r.to_numpy(), "rhat": rhat, "echeance": echeance}, index=dates).dropna()
                d = d[d.index >= DEBUT]
                if nom_cible == "bloomberg":
                    # Analyse faite APRES les premiers resultats (exploratoire) : d'ou vient le gain ?
                    for lab, x in (("avec echeance", d[d["echeance"]]), ("sans echeance", d[~d["echeance"]])):
                        if len(x):
                            decompo.append({"marche": b, "horizon": h, "fenetre": lab, "n": len(x),
                                            "ratio_rmse": np.sqrt(((x["r"] - x["rhat"]) ** 2).mean()) / np.sqrt((x["r"] ** 2).mean())})
                for per, m in (("2010-2026", slice(None)), ("calme", d.index <= FIN_CALME), ("crise", d.index > FIN_CALME)):
                    x = d.loc[m] if per != "2010-2026" else d
                    e_c, e_r = (x["r"] - x["rhat"]).to_numpy(), x["r"].to_numpy()
                    rmse_c, rmse_r = np.sqrt(np.mean(e_c ** 2)), np.sqrt(np.mean(e_r ** 2))
                    nz = (x["rhat"] != 0) & (x["r"] != 0)
                    ligne = {"marche": b, "cible": nom_cible, "horizon": h, "periode": per, "n": len(x),
                             "rmse_courbe": rmse_c, "rmse_marche_aleatoire": rmse_r,
                             "ratio_rmse": rmse_c / rmse_r, "biais_moyen": float(np.mean(e_c)),
                             "rhat_moyen": float(x["rhat"].mean()),
                             "part_contango_prevision": float((x["rhat"] > 0).mean()),
                             "sens_justes": float((np.sign(x["rhat"][nz]) == np.sign(x["r"][nz])).mean()) if nz.any() else np.nan}
                    if per == "2010-2026":
                        lo, hi, p = bootstrap_rmse(e_c, e_r, max(20, h), rng)
                        ligne.update({"ic99_bas_ecart_rmse": lo, "ic99_haut_ecart_rmse": hi, "p_courbe_pas_meilleure": p})
                    lignes.append(ligne)

    res = pd.DataFrame(lignes)
    princ = (res["periode"] == "2010-2026") & (res["cible"] == "bloomberg")
    p = res.loc[princ, "p_courbe_pas_meilleure"].to_numpy()
    o = np.argsort(p)
    m = len(p)
    passe = p[o] <= 0.05 * np.arange(1, m + 1) / m
    k = np.max(np.where(passe)[0]) + 1 if passe.any() else 0
    ret = np.zeros(m, bool)
    ret[o[:k]] = True
    res["retenu_BH"] = pd.Series(pd.NA, index=res.index, dtype="boolean")
    res.loc[princ, "retenu_BH"] = ret
    res["courbe_meilleure"] = pd.Series(pd.NA, index=res.index, dtype="boolean")
    res.loc[princ, "courbe_meilleure"] = (res.loc[princ, "ic99_haut_ecart_rmse"] < 0) & ret
    res.to_csv(MET / "courbe_benchmark.csv", index=False)
    pd.DataFrame(controle).to_csv(MET / "courbe_controle_tete.csv", index=False)
    pd.DataFrame(decompo).to_csv(MET / "courbe_decomposition_echeances.csv", index=False)

    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(pd.DataFrame(controle).to_string(index=False))
    print(res[res["periode"] == "2010-2026"][["marche", "cible", "horizon", "n", "rmse_courbe", "rmse_marche_aleatoire",
                                             "ratio_rmse", "biais_moyen", "sens_justes", "ic99_bas_ecart_rmse",
                                             "ic99_haut_ecart_rmse", "p_courbe_pas_meilleure", "retenu_BH",
                                             "courbe_meilleure"]].round(4).to_string(index=False))
    print(res[(res["periode"] != "2010-2026") & (res["cible"] == "bloomberg")].pivot_table(
        index=["marche", "horizon"], columns="periode", values=["ratio_rmse", "biais_moyen", "sens_justes"]).round(3).to_string())


if __name__ == "__main__":
    main()
