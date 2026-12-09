"""Point 15.2 et amendement 16 : nettoyage de l'export Bloomberg et serie negociable.

Entrees (data/raw/bloomberg/, hors depot, donnees sous licence) :
- cacao_bloomberg.xlsx : generiques CC1-6 et QC1-6, GBPUSD, contrats et leurs dates
- cacao_bloomberg_complement.xlsx : volatilite implicite 30 jours CC1 et QC1

Regles appliquees, fixees avant calcul :
- la ligne du jour de l'extraction (2026-12-08) est exclue (amendement 16) ;
- rien n'est complete : une valeur absente reste absente ;
- contrat detenu : on passe au suivant 10 seances avant la plus proche de FUT_NOTICE_FIRST
  et LAST_TRADEABLE_DT (amendement 16). Le jour du passage, la position est cloturee sur
  l'ancien contrat et ouverte sur le nouveau au meme cours de cloture (point 15.2) ;
- rendement quotidien = variation du contrat detenu la veille au soir ; aucun cout ici
  (les couts du point 15.5 sont appliques par les strategies).

Sorties (data/processed/, hors depot) :
- bbg_generiques.parquet : format long date, bourse, rang, contrat, prix, OI, volume, OHLC
- bbg_contrats.parquet   : contrats 2004-2027 avec dates et date de passage
- bbg_serie_negociable.parquet : par bourse, contrat detenu, prix, rendement, passage
- bbg_marche.parquet     : GBPUSD et volatilites implicites
Controles : outputs/metriques/bbg_controles.csv

Usage : .venv/Scripts/python.exe scripts/51_nettoyer_bloomberg.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BRUT = ROOT / "data/raw/bloomberg"
SORTIE = ROOT / "data/processed"
METRIQUES = ROOT / "outputs/metriques"
JOUR_EXTRACTION = pd.Timestamp("2026-12-08")
SEANCES_AVANT = 10
BOURSES = {"ny": "CC", "ldn": "QC"}
MOIS = "FGHJKMNQUVXZ"


def lire(classeur: dict, nom: str) -> pd.DataFrame:
    d = classeur[nom].copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d[d["date"] < JOUR_EXTRACTION]          # amendement 16
    return d.set_index("date").sort_index()


def cle_contrat(code: str, date_obs: pd.Timestamp | None = None, annee_fin: int | None = None) -> tuple | None:
    """'CCH05', 'CCZ6' ou 'CCK8 Comdty' -> (racine, mois, annee complete)."""
    if not isinstance(code, str) or not code.strip():
        return None
    c = code.split()[0]
    racine, mois, chiffres = c[:2], c[2], c[3:]
    if mois not in MOIS or not chiffres.isdigit():
        return None
    if annee_fin is not None:                      # table des contrats : annee lue sur la date de fin
        return racine, mois, annee_fin
    if len(chiffres) == 2:
        a = int(chiffres)
        return racine, mois, (1900 + a) if a >= 60 else (2000 + a)
    # un chiffre : premiere annee >= annee d'observation qui finit par ce chiffre
    a = date_obs.year
    while a % 10 != int(chiffres):
        a += 1
    return racine, mois, a


def contrats(classeur: dict, nom: str, seances: pd.DatetimeIndex) -> pd.DataFrame:
    c = classeur[nom].copy()
    for col in ("FUT_NOTICE_FIRST", "LAST_TRADEABLE_DT"):
        c[col] = pd.to_datetime(c[col])
    c["cle"] = [cle_contrat(t, annee_fin=d.year) for t, d in zip(c["contrat"], c["LAST_TRADEABLE_DT"])]
    c = c[(c["LAST_TRADEABLE_DT"] >= "2004-06-01") & (c["LAST_TRADEABLE_DT"] <= "2028-12-31")].copy()
    c["code"] = ["".join(map(str, k)) if k else None for k in c["cle"]]
    c["date_limite"] = c[["FUT_NOTICE_FIRST", "LAST_TRADEABLE_DT"]].min(axis=1)
    # date de passage : la 10e seance avant la date limite (seances de la bourse)
    brut = seances.searchsorted(c["date_limite"].values, side="left")
    # Date limite apres la derniere seance connue : les seances futures ne sont pas encore
    # observees. On compte alors 10 jours ouvres (approximation, feries ignores), et la
    # colonne passage_approche le signale. Cela ne touche que les contrats en fin d'echantillon.
    c["date_passage"] = [seances[b - SEANCES_AVANT] if SEANCES_AVANT <= b < len(seances)
                         else (lim - pd.offsets.BDay(SEANCES_AVANT) if b >= len(seances) else pd.NaT)
                         for b, lim in zip(brut, c["date_limite"])]
    c["passage_approche"] = brut >= len(seances)
    return c.sort_values("date_limite").reset_index(drop=True)


def serie_negociable(gen: pd.DataFrame, tab: pd.DataFrame, seances: pd.DatetimeIndex) -> pd.DataFrame:
    """Contrat detenu a chaque cloture, prix et rendement, sans aucun remplissage."""
    prix = gen.dropna(subset=["contrat"]).pivot_table(index="date", columns="contrat", values="PX_LAST", aggfunc="first")
    lignes, precedent = [], None
    passages = tab.dropna(subset=["date_passage"])
    for t in seances:
        # contrat detenu a la cloture t : le premier dont la date de passage est strictement apres t
        k = passages[passages["date_passage"] > t]
        detenu = k.iloc[0]["code"] if len(k) else None
        p_detenu = prix.at[t, detenu] if detenu in prix.columns and t in prix.index else np.nan
        rendement = np.nan
        if precedent is not None:
            # rendement du jour t sur le contrat detenu a la cloture t-1
            c_veille, t_veille = precedent
            if c_veille in prix.columns:
                p0 = prix.at[t_veille, c_veille] if t_veille in prix.index else np.nan
                p1 = prix.at[t, c_veille] if t in prix.index else np.nan
                rendement = p1 / p0 - 1 if pd.notna(p0) and pd.notna(p1) else np.nan
        lignes.append({"date": t, "contrat_detenu": detenu,
                       "prix_detenu": p_detenu, "rendement": rendement,
                       "passage": precedent is not None and detenu != precedent[0]})
        precedent = (detenu, t)
    s = pd.DataFrame(lignes).set_index("date")
    s["indice"] = (1 + s["rendement"].fillna(0)).cumprod() * 100   # indice de suivi seulement
    s.loc[s["rendement"].isna(), "indice"] = np.nan
    return s


def main() -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    METRIQUES.mkdir(parents=True, exist_ok=True)
    x = pd.read_excel(BRUT / "cacao_bloomberg.xlsx", sheet_name=None)
    comp = pd.read_excel(BRUT / "cacao_bloomberg_complement.xlsx", sheet_name=None)

    longs, tables, series, controles = [], [], [], []
    for bourse, racine in BOURSES.items():
        morceaux = []
        for k in range(1, 7):
            p1 = lire(x, f"{bourse}_{racine.lower()}{k}_p1" if bourse == "ldn" else f"ny_cc{k}_p1")
            p3 = lire(x, f"{bourse}_{racine.lower()}{k}_p3" if bourse == "ldn" else f"ny_cc{k}_p3")
            d = p1.join(p3, how="left")
            d["rang"] = k
            d["bourse"] = bourse
            morceaux.append(d)
        g = pd.concat(morceaux).reset_index()
        g["cle"] = [cle_contrat(c, date_obs=t) for c, t in zip(g["FUT_CUR_GEN_TICKER"], g["date"])]
        g["contrat"] = ["".join(map(str, c)) if c else None for c in g["cle"]]
        # Certains jours (feries americains surtout), Bloomberg donne le prix d'un generique
        # mais pas FUT_CUR_GEN_TICKER. Un generique ne change de contrat qu'a l'echeance :
        # si le contrat est le meme la seance d'avant et celle d'apres, c'est forcement lui.
        # Sinon, l'identifiant reste vide. Aucun prix n'est touche.
        g = g.sort_values(["rang", "date"])
        avant = g.groupby("rang")["contrat"].ffill()
        apres = g.groupby("rang")["contrat"].bfill()
        deduit = g["contrat"].isna() & g["PX_LAST"].notna() & (avant == apres)
        g.loc[deduit, "contrat"] = avant[deduit]
        n_deduits = int(deduit.sum())
        seances = pd.DatetimeIndex(sorted(g.loc[g["PX_LAST"].notna(), "date"].unique()))
        tab = contrats(x, "contrats_ny" if bourse == "ny" else "contrats_ldn_qc", seances)
        tab["bourse"] = bourse
        s = serie_negociable(g, tab, seances)
        s["bourse"] = bourse

        # controles
        n_sans_contrat = int(g["cle"].isna().sum())
        inconnus = set(g["contrat"].dropna()) - set(tab["code"])
        manquants = int(s["prix_detenu"].isna().sum())
        controles += [
            {"bourse": bourse, "controle": "seances", "valeur": len(seances)},
            {"bourse": bourse, "controle": "lignes sans contrat identifie (brut)", "valeur": n_sans_contrat},
            {"bourse": bourse, "controle": "contrats deduits (meme contrat avant et apres)", "valeur": n_deduits},
            {"bourse": bourse, "controle": "lignes avec prix mais sans contrat apres deduction",
             "valeur": int((g["contrat"].isna() & g["PX_LAST"].notna()).sum())},
            {"bourse": bourse, "controle": "contrats des generiques absents de la table", "valeur": len(inconnus)},
            {"bourse": bourse, "controle": "passages de contrat", "valeur": int(s["passage"].sum())},
            {"bourse": bourse, "controle": "jours sans prix du contrat detenu", "valeur": manquants},
            {"bourse": bourse, "controle": "rendements absents", "valeur": int(s["rendement"].isna().sum())},
            {"bourse": bourse, "controle": "max |rendement| (%)", "valeur": round(100 * s["rendement"].abs().max(), 2)},
            {"bourse": bourse, "controle": "date du max |rendement|", "valeur": str(s["rendement"].abs().idxmax().date())},
        ]
        if inconnus:
            print(f"{bourse} : contrats inconnus {sorted(inconnus)[:5]}")
        longs.append(g.drop(columns="cle"))
        tables.append(tab.drop(columns="cle"))
        series.append(s)

    gen = pd.concat(longs, ignore_index=True)
    gen.to_parquet(SORTIE / "bbg_generiques.parquet")
    pd.concat(tables, ignore_index=True).to_parquet(SORTIE / "bbg_contrats.parquet")
    neg = pd.concat(series)
    neg.to_parquet(SORTIE / "bbg_serie_negociable.parquet")

    marche = pd.concat({
        "gbpusd": lire(x, "gbpusd")["PX_LAST"],
        "ivol30_ny": lire(comp, "ny_cc1_ivol").iloc[:, 0],
        "ivol30_ldn": lire(comp, "ldn_qc1_ivol").iloc[:, 0],
    }, axis=1)
    marche.to_parquet(SORTIE / "bbg_marche.parquet")

    # comparaison au CC=F de Yahoo (serie de reference du projet)
    ccf = pd.read_parquet(ROOT / "data/live/cc_f.parquet")["Close"]
    ccf.index = pd.to_datetime(ccf.index)
    cc1 = gen[(gen["bourse"] == "ny") & (gen["rang"] == 1)].set_index("date")["PX_LAST"]
    j = pd.concat({"ccf": ccf, "cc1": cc1}, axis=1, sort=True).dropna()
    ecart = (j["ccf"] / j["cc1"] - 1).abs()
    rdt = j.pct_change().dropna()
    controles += [
        {"bourse": "ny", "controle": "CC=F vs CC1 : jours communs", "valeur": len(j)},
        {"bourse": "ny", "controle": "CC=F vs CC1 : part des jours a moins de 0,5 % (%)", "valeur": round(100 * (ecart < 0.005).mean(), 1)},
        {"bourse": "ny", "controle": "CC=F vs CC1 : correlation des rendements", "valeur": round(rdt.corr().iloc[0, 1], 4)},
        {"bourse": "ny", "controle": "CC=F vs CC1 : ecart max (%)", "valeur": round(100 * ecart.max(), 1)},
        {"bourse": "ny", "controle": "CC=F vs CC1 : date de l'ecart max", "valeur": str(ecart.idxmax().date())},
    ]
    # le rendement de la serie negociable ne doit pas contenir les sauts de passage
    s_ny = neg[neg["bourse"] == "ny"]
    j2 = pd.concat({"ccf": ccf.pct_change(), "neg": s_ny["rendement"]}, axis=1, sort=True).dropna()
    controles += [
        {"bourse": "ny", "controle": "max |rendement| CC=F (%)", "valeur": round(100 * j2["ccf"].abs().max(), 1)},
        {"bourse": "ny", "controle": "max |rendement| serie negociable (%)", "valeur": round(100 * j2["neg"].abs().max(), 1)},
        {"bourse": "ny", "controle": "jours ou |rendement CC=F| > 10 %", "valeur": int((j2["ccf"].abs() > 0.10).sum())},
        {"bourse": "ny", "controle": "jours ou |rendement serie negociable| > 10 %", "valeur": int((j2["neg"].abs() > 0.10).sum())},
    ]
    ctrl = pd.DataFrame(controles)
    ctrl.to_csv(METRIQUES / "bbg_controles.csv", index=False)
    print(ctrl.to_string(index=False))


if __name__ == "__main__":
    main()
