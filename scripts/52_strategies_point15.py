"""Point 15 du protocole (amendements 16 et 17) : test des strategies sur les futures cacao.

Regles : protocole.md, points 15.2 a 15.7, precisees au point 17 avant ce calcul.
Rien n'est ajuste apres coup : toutes les combinaisons sont gardees, y compris perdantes.

Entrees (data/processed/, issues de scripts/51) : bbg_serie_negociable, bbg_generiques,
bbg_contrats, bbg_marche.
Sorties :
- outputs/metriques/pt15_resultats.csv  : mesures par combinaison et par periode
- outputs/metriques/pt15_inference.csv  : ecarts de Sharpe, IC 99 %, BH, Sharpe degonfle
- outputs/metriques/pt15_validation.csv : les cinq conditions du point 15.7
- data/processed/pt15_rendements.parquet : rendements nets quotidiens (hors depot)
- data/processed/pt15_signaux.parquet    : signaux, sigma HAR, pente de la courbe (pour l'outil)

Ce sont des resultats de modele testes sur le passe, pas un conseil en investissement.
Usage : .venv/Scripts/python.exe scripts/52_strategies_point15.py
"""
from __future__ import annotations

from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data/processed"
MET = ROOT / "outputs/metriques"
A = 252
CIBLE, PLAFOND = 0.15, 1.5
COUT_UNITAIRE = 15.0            # 10 (1 echelon) + 5 (commission), par cote et par contrat
TAILLE_CONTRAT = 10.0           # tonnes
DEMARRAGE = 250
BLOC, TIRAGES, GRAINE = 60, 2000, 42
FIN_CALME, DEBUT_CRISE = pd.Timestamp("2023-12-31"), pd.Timestamp("2024-01-01")
TENDANCE = (20, 60, 120, 250)
MOYEN_TERME = {"T120", "T250", "TC", "C1", "TC+C1"}
N = NormalDist()


# ---------------------------------------------------------------- volatilite
def vol_features(r0: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({f"vol{n}": r0.rolling(n).std() * np.sqrt(A) for n in (5, 20, 60)})


def sigma_har(r0: pd.Series, h: int = 20) -> pd.Series:
    """HAR reestime chaque 1er janvier, sur les dates dont la cible est connue avant cette date."""
    X = vol_features(r0)
    cible = r0.rolling(h).std().shift(-h) * np.sqrt(A)
    idx = r0.index
    sortie = pd.Series(np.nan, index=idx)
    for annee in sorted(set(idx.year)):
        debut = pd.Timestamp(f"{annee}-01-01")
        avant = np.where(idx < debut)[0]
        if len(avant) == 0:
            continue
        dernier_connu = avant[-1] - h          # cible des h seances suivantes entierement avant debut
        if dernier_connu < 0:
            continue
        ok = X.iloc[: dernier_connu + 1].notna().all(axis=1) & cible.iloc[: dernier_connu + 1].notna()
        Xa, ya = X.iloc[: dernier_connu + 1][ok], cible.iloc[: dernier_connu + 1][ok]
        if len(Xa) < 100:
            continue
        m = LinearRegression().fit(Xa, ya)
        dans = (idx.year == annee) & X.notna().all(axis=1).to_numpy()
        sortie[dans] = m.predict(X[dans])
    return sortie.clip(lower=1e-4)


def echelle(sig: pd.Series) -> pd.Series:
    return np.minimum(CIBLE / sig, PLAFOND)


# ---------------------------------------------------------------- donnees par marche
def charger():
    neg = pd.read_parquet(PROC / "bbg_serie_negociable.parquet")
    gen = pd.read_parquet(PROC / "bbg_generiques.parquet")
    tab = pd.read_parquet(PROC / "bbg_contrats.parquet")
    mar = pd.read_parquet(PROC / "bbg_marche.parquet")
    marches = {}
    for b in ("ny", "ldn"):
        s = neg[neg["bourse"] == b].copy()
        g = gen[gen["bourse"] == b].dropna(subset=["contrat"])
        close = g.pivot_table(index="date", columns="contrat", values="PX_LAST", aggfunc="first")
        high = g.pivot_table(index="date", columns="contrat", values="PX_HIGH", aggfunc="first")
        low = g.pivot_table(index="date", columns="contrat", values="PX_LOW", aggfunc="first")
        t = tab[tab["bourse"] == b].sort_values("date_limite").reset_index(drop=True)
        suivant = dict(zip(t["code"], t["code"].shift(-1)))
        fin = dict(zip(t["code"], t["LAST_TRADEABLE_DT"]))
        idx = s.index
        held = s["contrat_detenu"]

        def lire(tab_px, dates, codes):
            out = np.full(len(dates), np.nan)
            for i, (d, c) in enumerate(zip(dates, codes)):
                if isinstance(c, str) and c in tab_px.columns and d in tab_px.index:
                    out[i] = tab_px.at[d, c]
            return out

        p2_code = held.map(suivant)
        p1 = lire(close, idx, held)
        p2 = lire(close, idx, p2_code)
        ecart_ans = np.array([((fin.get(b2) - fin.get(b1)).days / 365.25)
                              if isinstance(b1, str) and isinstance(b2, str) and b1 in fin and b2 in fin else np.nan
                              for b1, b2 in zip(held, p2_code)])
        veille = pd.DatetimeIndex([idx[0]]).append(idx[:-1])     # seance precedente de chaque date
        prev_close = lire(close, veille, held)                       # cloture de la veille du contrat detenu
        prev_close[0] = np.nan
        hi, lo = lire(high, idx, held), lire(low, idx, held)
        tr = (np.fmax(hi, prev_close) - np.fmin(lo, prev_close)) / prev_close
        marches[b] = pd.DataFrame({
            "r": s["rendement"], "passage": s["passage"].astype(bool),
            "prix": pd.Series(p1, index=idx).ffill(),            # sert seulement au cout
            "p1": p1, "p2": p2, "ecart_ans": ecart_ans,
            "tr": tr, "indice": s["indice"].ffill(),
        }, index=idx)
    return marches, mar["gbpusd"]


# ---------------------------------------------------------------- signaux
def signaux(m: pd.DataFrame) -> pd.DataFrame:
    r0 = m["r"].fillna(0)
    lr = np.log1p(r0)
    out = {}
    for L in TENDANCE:
        out[f"T{L}"] = np.where(lr.rolling(L).sum() > 0, 1.0, -1.0)
        out[f"T{L}"] = pd.Series(out[f"T{L}"], index=m.index).where(lr.rolling(L).sum().notna())
    out = pd.DataFrame(out, index=m.index)
    out["TC"] = out[[f"T{L}" for L in TENDANCE]].mean(axis=1, skipna=False)
    c1 = pd.Series(np.where(m["p1"] > m["p2"], 1.0, -1.0), index=m.index)
    c1[m["p1"].isna() | m["p2"].isna()] = np.nan
    out["C1"] = c1.ffill()
    out["TC+C1"] = out[["TC", "C1"]].mean(axis=1, skipna=False)
    out["pente_annuelle"] = (np.log(m["p2"]) - np.log(m["p1"])) / m["ecart_ans"]
    return out


def reviser(x: pd.Series, debut: int, pas: int) -> pd.Series:
    """Ne garde la valeur qu'aux seances de revision (toutes les `pas` seances depuis `debut`)."""
    y = pd.Series(np.nan, index=x.index)
    pos = np.arange(debut, len(x), pas)
    y.iloc[pos] = x.iloc[pos].to_numpy()
    return y.ffill()


def appliquer_stop(cible: pd.Series, signal: pd.Series, indice: pd.Series, atr: pd.Series) -> pd.Series:
    """Stop suiveur a 3 etendues moyennes ; position a 0 jusqu'au changement de signe du signal."""
    c, s, ind, a = cible.to_numpy().copy(), np.sign(signal.to_numpy()), indice.to_numpy(), atr.to_numpy()
    sortie = np.zeros(len(c))
    arrete, signe_arret, signe_pos, extreme = False, 0.0, 0.0, np.nan
    for t in range(len(c)):
        e_t = sortie[t - 1] if t > 0 else 0.0          # exposition prise a la cloture t
        sp = np.sign(e_t)
        if sp != signe_pos:
            signe_pos, extreme = sp, ind[t]
        elif sp != 0 and not np.isnan(ind[t]):
            extreme = max(extreme, ind[t]) if sp > 0 else min(extreme, ind[t])
        touche = False
        if sp != 0 and not np.isnan(a[t]) and not np.isnan(ind[t]):
            touche = ind[t] < extreme * (1 - 3 * a[t]) if sp > 0 else ind[t] > extreme * (1 + 3 * a[t])
        if touche:
            arrete, signe_arret = True, s[t]
        if arrete and s[t] != signe_arret:
            arrete = False
        sortie[t] = 0.0 if arrete else (0.0 if np.isnan(c[t]) else c[t])
    return pd.Series(sortie, index=cible.index)


def pnl(cible: pd.Series, r: pd.Series, cout_u: pd.Series, passage: pd.Series, mult: float) -> pd.DataFrame:
    """cible fixee a la cloture t ; exposition e_t = cible_{t-1} ; rendement du jour t = e_{t-1} * r_t."""
    e = cible.fillna(0).shift(1).fillna(0)
    brut = e.shift(1).fillna(0) * r.fillna(0)
    de = (e - e.shift(1).fillna(0)).abs()
    trade = np.where(passage, e.shift(1).fillna(0).abs() + e.abs(), de)
    cout = trade * cout_u * mult
    return pd.DataFrame({"expo": e, "brut": brut, "cout": cout, "net": brut - cout, "rotation": trade})


# ---------------------------------------------------------------- mesures
def mesures(d: pd.DataFrame) -> dict:
    x = d["net"]
    if len(x) < 20:
        return {}
    v = x.std() * np.sqrt(A)
    rdt = x.mean() * A
    valeur = (1 + x).cumprod()
    mdd = (valeur / valeur.cummax() - 1).min()
    expo = d["expo"].shift(1).fillna(0)
    tenu = expo != 0
    signe = np.sign(d["expo"])
    suites = (signe != signe.shift()).cumsum()
    durees = signe.groupby(suites).agg(["first", "size"])
    durees = durees[durees["first"] != 0]["size"]
    brut = d["brut"].sum()
    return {
        "rendement_annuel": rdt, "volatilite_annuelle": v, "sharpe": rdt / v if v > 0 else np.nan,
        "perte_max": mdd, "calmar": rdt / abs(mdd) if mdd < 0 else np.nan,
        "pire_mois": x.groupby([x.index.year, x.index.month]).sum().min(),
        "part_seances_gagnantes": (x[tenu] > 0).mean() if tenu.any() else np.nan,
        "duree_moyenne_detention": durees.mean() if len(durees) else np.nan,
        "rotation_annuelle": d["rotation"].sum() / (len(d) / A),
        "part_couts_dans_brut": d["cout"].sum() / brut if brut > 0 else np.nan,
        "n_seances": len(x),
    }


def sharpe(x: np.ndarray) -> np.ndarray:
    s = x.std(axis=-1)
    return np.where(s > 0, x.mean(axis=-1) / s * np.sqrt(A), np.nan)


def blocs(n: int, rng) -> np.ndarray:
    k = int(np.ceil(n / BLOC))
    starts = rng.integers(0, n - BLOC + 1, size=(TIRAGES, k))
    return (starts[:, :, None] + np.arange(BLOC)).reshape(TIRAGES, -1)[:, :n]


# ---------------------------------------------------------------- principal
def main() -> None:
    marches, fx = charger()
    lignes, inf, series, sig_out = [], [], {}, []
    rng = np.random.default_rng(GRAINE)

    def periodes(idx, debut):
        return {"ensemble": (idx >= debut), "calme": (idx >= debut) & (idx <= FIN_CALME),
                "crise": (idx >= max(debut, DEBUT_CRISE))}

    configs = {}   # cle -> (DataFrame pnl, debut, reference R1 associee)
    for b, m in marches.items():
        sg = signaux(m)
        r0 = m["r"].fillna(0)
        sig_h = sigma_har(r0)
        sig_60 = (r0.rolling(60).std() * np.sqrt(A)).clip(lower=1e-4)
        atr = m["tr"].rolling(20, min_periods=10).mean()
        cout_u = COUT_UNITAIRE / (TAILLE_CONTRAT * m["prix"])
        pos0 = max(DEMARRAGE, int(np.argmax(sig_h.notna().to_numpy())))
        debut = m.index[pos0]
        sig_out.append(sg.assign(sigma_har=sig_h, bourse=b))
        for taille, sgm in (("har", sig_h), ("vol60", sig_60)):
            ech = echelle(sgm)
            for mult, cnom in ((1.0, "base"), (2.0, "doubles")):
                r1 = pnl(ech.where(m.index >= debut), m["r"], cout_u, m["passage"], mult)
                configs[(b, "R1", taille, "sans", cnom)] = (r1, debut)
                configs[(b, "R0", taille, "sans", cnom)] = (r1 * 0, debut)
            for strat in ("T20", "T60", "T120", "T250", "TC", "C1", "TC+C1"):
                brut_cible = (sg[strat] * ech).where(m.index >= debut)
                cible = reviser(brut_cible, pos0, 5) if strat in MOYEN_TERME else brut_cible
                signal_rev = reviser(sg[strat], pos0, 5) if strat in MOYEN_TERME else sg[strat]
                for stop in ("sans", "avec"):
                    c = appliquer_stop(cible, signal_rev, m["indice"], atr) if stop == "avec" else cible
                    for mult, cnom in ((1.0, "base"), (2.0, "doubles")):
                        configs[(b, strat, taille, stop, cnom)] = (pnl(c, m["r"], cout_u, m["passage"], mult), debut)

    # L-NY : seances communes
    ny, ldn = marches["ny"], marches["ldn"]
    com = ny.index.intersection(ldn.index)
    f = fx.reindex(com)
    s_ecart = np.log(ldn["p1"].reindex(com) * f) - np.log(ny["p1"].reindex(com))
    moy = s_ecart.rolling(250).mean().shift(1)
    et = s_ecart.rolling(250).std().shift(1)
    z = (s_ecart - moy) / et
    etat, pos = 0.0, []
    for v in z.to_numpy():
        if np.isnan(v):
            pos.append(etat if etat else np.nan)
            continue
        if etat == 0:
            etat = -1.0 if v > 2 else (1.0 if v < -2 else 0.0)
        elif (etat < 0 and v <= 0) or (etat > 0 and v >= 0):
            etat = 0.0
        pos.append(etat)
    signal_lny = pd.Series(pos, index=com)
    r_ecart = ldn["r"].reindex(com) - ny["r"].reindex(com)
    r0e = r_ecart.fillna(0)
    passage_l = ldn["passage"].reindex(com).fillna(False).astype(bool)
    passage_n = ny["passage"].reindex(com).fillna(False).astype(bool)
    cu_l = COUT_UNITAIRE / (TAILLE_CONTRAT * ldn["prix"].reindex(com))
    cu_n = COUT_UNITAIRE / (TAILLE_CONTRAT * ny["prix"].reindex(com))
    sig_he = sigma_har(r0e)
    pos0 = max(DEMARRAGE, int(np.argmax((sig_he.notna() & z.notna()).to_numpy())))
    debut_lny = com[pos0]
    for taille, sgm in (("har", sig_he), ("vol60", (r0e.rolling(60).std() * np.sqrt(A)).clip(lower=1e-4))):
        cible = (signal_lny.fillna(0) * echelle(sgm)).where(com >= debut_lny)
        for mult, cnom in ((1.0, "base"), (2.0, "doubles")):
            jl = pnl(cible, r_ecart, cu_l, passage_l, mult)
            jn = pnl(cible, r_ecart * 0, cu_n, passage_n, mult)   # jambe New York : couts seulement
            d = jl.copy()
            d["cout"] = jl["cout"] + jn["cout"]
            d["rotation"] = jl["rotation"] + jn["rotation"]
            d["net"] = d["brut"] - d["cout"]
            configs[("ldn-ny", "L-NY", taille, "sans", cnom)] = (d, debut_lny)

    # mesures par periode
    for (b, strat, taille, stop, cnom), (d, debut) in configs.items():
        if strat == "R0":
            continue
        for per, masque in periodes(d.index, debut).items():
            mz = mesures(d[masque])
            if mz:
                lignes.append({"marche": b, "strategie": strat, "taille": taille, "stop": stop,
                               "couts": cnom, "periode": per, "debut": d.index[masque][0].date(), **mz})
        series[f"{b}|{strat}|{taille}|{stop}|{cnom}"] = d["net"]
    res = pd.DataFrame(lignes)
    res.to_csv(MET / "pt15_resultats.csv", index=False)

    # inference : bootstrap par blocs sur la periode d'ensemble, apparie a R1
    tests = [(k, v) for k, v in configs.items() if k[1] not in ("R0", "R1")]
    sharpes_ens = []
    for (b, strat, taille, stop, cnom), (d, debut) in tests:
        ref_b = "ny" if b == "ldn-ny" else b
        r1, _ = configs[(ref_b, "R1", taille, "sans", cnom)]
        j = pd.concat({"s": d["net"], "r1": r1["net"]}, axis=1, sort=True)
        j = j[j.index >= debut].dropna()
        x = j.to_numpy().T
        ib = blocs(x.shape[1], rng)
        sb, rb = sharpe(x[0][ib]), sharpe(x[1][ib])
        s_hat, r_hat = sharpe(x[0]), sharpe(x[1])
        diff = sb - rb
        sk = pd.Series(x[0]).skew()
        ku = pd.Series(x[0]).kurt() + 3
        inf.append({"marche": b, "strategie": strat, "taille": taille, "stop": stop, "couts": cnom,
                    "sharpe": s_hat, "sharpe_R1": r_hat, "ecart_vs_R1": s_hat - r_hat,
                    "ic99_bas_vs_R1": np.nanpercentile(diff, 0.5), "ic99_haut_vs_R1": np.nanpercentile(diff, 99.5),
                    "p_vs_R1": np.mean(diff <= 0),
                    "ic99_bas_vs_R0": np.nanpercentile(sb, 0.5), "ic99_haut_vs_R0": np.nanpercentile(sb, 99.5),
                    "p_vs_R0": np.mean(sb <= 0), "n": x.shape[1], "asymetrie": sk, "kurtosis": ku})
        sharpes_ens.append(s_hat)
    inf = pd.DataFrame(inf)
    # Benjamini-Hochberg a 5 % sur toutes les combinaisons
    p = inf["p_vs_R1"].to_numpy()
    ordre = np.argsort(p)
    m_ = len(p)
    seuil = 0.05 * np.arange(1, m_ + 1) / m_
    passe = p[ordre] <= seuil
    kmax = np.max(np.where(passe)[0]) + 1 if passe.any() else 0
    retenu = np.zeros(m_, bool)
    retenu[ordre[:kmax]] = True
    inf["retenu_BH"] = retenu
    # Sharpe degonfle (Bailey et Lopez de Prado, 2014), Sharpe quotidiens
    sr_j = inf["sharpe"].to_numpy() / np.sqrt(A)
    var_sr = np.nanvar(sr_j, ddof=1)
    gamma = 0.5772156649
    sr0 = np.sqrt(var_sr) * ((1 - gamma) * N.inv_cdf(1 - 1 / m_) + gamma * N.inv_cdf(1 - 1 / (m_ * np.e)))
    dsr = []
    for s_, n_, sk, ku in zip(sr_j, inf["n"], inf["asymetrie"], inf["kurtosis"]):
        den = 1 - sk * s_ + (ku - 1) / 4 * s_ ** 2
        dsr.append(N.cdf((s_ - sr0) * np.sqrt(n_ - 1) / np.sqrt(den)) if den > 0 else np.nan)
    inf["sharpe_degonfle_proba"] = dsr
    inf["nb_essais"] = m_
    inf.to_csv(MET / "pt15_inference.csv", index=False)

    # validation (point 15.7), taille HAR, couts de base, avec et sans stop
    ens = res[res["periode"] == "ensemble"].set_index(["marche", "strategie", "taille", "stop", "couts"])
    per = res.set_index(["marche", "strategie", "taille", "stop", "couts", "periode"])
    iv = inf.set_index(["marche", "strategie", "taille", "stop", "couts"])
    val = []
    for (b, strat, taille, stop, cnom) in iv.index:
        if taille != "har" or cnom != "base":
            continue
        k = (b, strat, taille, stop, cnom)
        c1 = bool(iv.at[k, "ic99_bas_vs_R1"] > 0 and iv.at[k, "retenu_BH"])
        try:
            c2 = bool(per.at[(*k, "calme"), "sharpe"] > 0 and per.at[(*k, "crise"), "sharpe"] > 0)
        except KeyError:
            c2 = False
        kd = (b, strat, taille, stop, "doubles")
        c3 = bool(ens.at[kd, "rendement_annuel"] > 0) if kd in ens.index else False
        if b == "ldn-ny":
            c4 = True
        else:
            autre = "ldn" if b == "ny" else "ny"
            ka = (autre, strat, taille, stop, cnom)
            c4 = bool(np.sign(ens.at[k, "sharpe"]) == np.sign(ens.at[ka, "sharpe"])) if ka in ens.index else False
        ref_b = "ny" if b == "ldn-ny" else b
        c5 = bool(abs(ens.at[k, "perte_max"]) < abs(ens.at[(ref_b, "R1", taille, "sans", cnom), "perte_max"]))
        val.append({"marche": b, "strategie": strat, "taille": taille, "stop": stop,
                    "c1_bat_R1_IC99_BH": c1, "c2_positif_calme_et_crise": c2, "c3_positif_couts_doubles": c3,
                    "c4_meme_signe_NY_LDN": c4, "c5_perte_max_inferieure_R1": c5,
                    "validee": all([c1, c2, c3, c4, c5])})
    val = pd.DataFrame(val)
    val.to_csv(MET / "pt15_validation.csv", index=False)

    pd.DataFrame(series).to_parquet(PROC / "pt15_rendements.parquet")
    pd.concat(sig_out).to_parquet(PROC / "pt15_signaux.parquet")

    pd.set_option("display.width", 250, "display.max_columns", 30)
    vue = res[(res["periode"] == "ensemble") & (res["taille"] == "har") & (res["couts"] == "base")]
    print(vue[["marche", "strategie", "stop", "debut", "rendement_annuel", "volatilite_annuelle", "sharpe",
               "perte_max", "rotation_annuelle"]].round(3).to_string(index=False))
    print()
    print(inf[(inf["taille"] == "har") & (inf["couts"] == "base")][
        ["marche", "strategie", "stop", "sharpe", "sharpe_R1", "ic99_bas_vs_R1", "ic99_haut_vs_R1", "p_vs_R1",
         "retenu_BH", "sharpe_degonfle_proba"]].round(3).to_string(index=False))
    print()
    print(val.to_string(index=False))
    print(f"\nCombinaisons testees : {m_} ; retenues par BH : {int(retenu.sum())} ; validees : {int(val['validee'].sum())}")


if __name__ == "__main__":
    main()
