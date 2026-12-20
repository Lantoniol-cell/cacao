"""Etape 1 : prevision probabiliste courante sur donnees publiques et ajout au registre prospectif.

Moteur : HAR close-a-close (variante publique du cacao-risk-engine), forme FHS, horizons 1, 5, 20 seances.
- Aucune derive : aucun signal directionnel n'a ete retenu ; la distribution est centree sur le prix de reference.
- Franchissements : simulation de barres journalieres, echelle close-a-close (amendement A2, statut experimental).
- Episode de forte volatilite a 20 seances (P7, seul test retenu du Risk Engine).
Benchmark enregistre a cote : EWMA (lambda 0,94) loi normale.

Registre (registre/registre_v3.csv) : ajout seul. Une ligne n'est jamais reecrite. Le statut d'emission est fixe
au moment de l'ecriture : "prospective" seulement si l'emission precede l'ouverture de la premiere seance de l'horizon.
Sortie : sortie/prevision_courante.json
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from cacao.v3.variables import variables
from cacao.v3.har import FEATS, HAR, TAUS, ewma_sigma
from cacao.v3.config import HORIZONS, PRIX_LIVE, REGISTRE, SORTIE, VERSION_MODELE
from cacao.v3.public import prix_publics, serie_publique
from cacao.v3.seances import ouverture_premiere_seance, seance_n

NSIM, TAUX = 20000, (.03, .05, .10)
QP = (.025, .05, .10, .25, .5, .75, .90, .95, .975)


def empreinte_code() -> str:
    h = hashlib.sha256()
    for f in sorted(Path(__file__).resolve().parent.glob("*.py")):  # tout le paquet cacao.v3
        h.update(f.read_bytes())
    return h.hexdigest()[:12]


def prevoir(maintenant: datetime | None = None, ecrire: bool = True) -> dict:
    maintenant = maintenant or datetime.now(timezone.utc)
    cc = prix_publics()
    d = serie_publique(cc)
    X = variables(d)
    A = X[FEATS["public"]].to_numpy(float)
    t = len(X) - 1
    while not np.isfinite(A[t]).all():
        t -= 1
    ref, prix = X.index[t], float(d["prix"].iloc[t])
    tous = np.arange(t + 1)
    alea = np.random.default_rng(42)
    r = d["r"].to_numpy(float)
    sig_e = ewma_sigma(r)[t]
    s1 = HAR(X, tous, 1, "public").sigma(A)
    T = np.column_stack([r, X["hc"].to_numpy(), X["lc"].to_numpy()])[:t + 1] / np.r_[np.nan, s1[:-1]][:t + 1, None]
    T = T[np.isfinite(T).all(1)]
    T[:, 0] -= T[:, 0].mean()
    T = T / T[:, 0].std()  # amendement A2 : echelle close-a-close
    emis = maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")
    ouverture = ouverture_premiere_seance(ref)
    statut = "prospective" if maintenant < ouverture else "retrospective (emise apres le debut de l'horizon)"
    out = {"date_reference": str(ref.date()), "prix_reference": prix, "source": "Yahoo Finance, CC=F (donnees publiques retardees)",
           "derniere_seance_fichier": str(cc.index[-1].date()), "genere_le_utc": emis, "version_modele": VERSION_MODELE,
           "empreinte_code": empreinte_code(), "statut_emission": statut, "ouverture_premiere_seance_utc": ouverture.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "historique": {"dates": [str(x.date()) for x in d.index[-800:]], "prix": d["prix"].iloc[-800:].round(1).tolist()},
           "horizons": {}}
    lignes = []
    for h in HORIZONS:
        m = HAR(X, tous, h, "public")
        sig = float(m.sigma(A[t:t + 1])[0])
        ech = sig * m.e
        j = alea.integers(0, len(T), (NSIM, h))
        tir = T[j] * sig / np.sqrt(h)
        c = np.cumsum(tir[:, :, 0], 1)
        hi, lo = (c + tir[:, :, 1]).max(1), (c + tir[:, :, 2]).min(1)
        hz = {"echeance_estimee": str(seance_n(ref, h).date()), "sigma_log": sig, "vol_annualisee": sig * np.sqrt(252 / h),
              "quantiles_log": [float(x) for x in sig * m.qe],
              "prix_quantiles": {f"{p:.3f}": prix * float(np.exp(np.quantile(ech, p))) for p in QP},
              "prix_moyen_corrige": prix * float(np.mean(np.exp(ech))), "prix_median": prix * float(np.exp(np.median(ech))),
              "p_hausse": float(np.mean(ech > 0)),
              "p_terminal": {f"{k}": {"hausse": float(np.mean(ech > np.log(1 + k))), "baisse": float(np.mean(ech < np.log(1 - k))),
                                      "absolu": float(np.mean((ech > np.log(1 + k)) | (ech < np.log(1 - k))))} for k in TAUX},
              "p_franchissement": {f"{k}": {"haut": float(np.mean(hi >= np.log(1 + k))), "bas": float(np.mean(lo <= np.log(1 - k))),
                                            "l_un_ou_l_autre": float(np.mean((hi >= np.log(1 + k)) | (lo <= np.log(1 - k))))} for k in TAUX},
              "max_sim": [float(x) for x in np.quantile(hi, TAUS)], "min_sim": [float(x) for x in np.quantile(lo, TAUS)],
              "ewma_sigma_log": float(sig_e * np.sqrt(h))}
        if h == 20:
            f = X["f_lrv20"].to_numpy()[:t - 19]
            thr = np.quantile(f[np.isfinite(f)], .8)
            res = np.sort(m.res_vol)
            hz["p_volatilite_haute"] = float(1 - np.searchsorted(res, thr - m.prevoir_log(A[t:t + 1])[0]) / len(res))
            hz["seuil_volatilite_haute_annualisee"] = float(np.exp(thr))
            hz["frequence_historique_volatilite_haute"] = float(np.mean(f[np.isfinite(f)] > thr))
        out["horizons"][str(h)] = hz
        commun = {"emis_le_utc": emis, "date_reference": out["date_reference"], "prix_reference": prix, "horizon_seances": h,
                  "echeance_estimee": hz["echeance_estimee"], "regle_echeance": f"{h}e seance de cotation apres {out['date_reference']}",
                  "statut_emission": statut, "version_modele": VERSION_MODELE, "empreinte_code": out["empreinte_code"],
                  "empreinte_donnees": hashlib.sha256(PRIX_LIVE.read_bytes()).hexdigest()[:16]}
        lignes.append({"id": f"V3-{ref:%Y%m%d}-h{h:02d}-HAR", **commun, "modele": "HAR public FHS", "sigma_log": sig,
                       **{f"q{k}": v for k, v in hz["prix_quantiles"].items()}, "p_hausse": hz["p_hausse"],
                       **{f"p_abs_{k}": v["absolu"] for k, v in hz["p_terminal"].items()},
                       **{f"p_touche_{k}": v["l_un_ou_l_autre"] for k, v in hz["p_franchissement"].items()},
                       "p_volatilite_haute": hz.get("p_volatilite_haute", np.nan),
                       "seuil_volatilite_haute": hz.get("seuil_volatilite_haute_annualisee", np.nan)})
        se = sig_e * np.sqrt(h)
        lignes.append({"id": f"V3-{ref:%Y%m%d}-h{h:02d}-EWMA", **commun, "modele": "EWMA normale (benchmark)", "sigma_log": se,
                       **{f"q{p:.3f}": prix * float(np.exp(se * stats.norm.ppf(p))) for p in QP},
                       **{f"p_abs_{k}": float(stats.norm.sf(np.log(1 + k) / se) + stats.norm.cdf(np.log(1 - k) / se)) for k in TAUX}})
    SORTIE.mkdir(exist_ok=True)
    if ecrire:
        if REGISTRE.exists() and pd.read_csv(REGISTRE)["id"].isin([l["id"] for l in lignes]).any():
            # une prevision existe deja pour cette seance : on ne la remplace pas par un calcul plus recent
            print("prevision deja enregistree pour", out["date_reference"], ": rien n'est reecrit")
            return out
        (SORTIE / "prevision_courante.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        ajouter_au_registre(pd.DataFrame(lignes))
    return out


def ajouter_au_registre(N: pd.DataFrame) -> int:
    """Ajout seul : les identifiants deja presents ne sont ni reecrits ni dupliques."""
    REGISTRE.parent.mkdir(exist_ok=True)
    if REGISTRE.exists():
        ancien = pd.read_csv(REGISTRE)
        N = N[~N["id"].isin(ancien["id"])]
        if len(N):
            pd.concat([ancien, N], ignore_index=True).to_csv(REGISTRE, index=False)
    elif len(N):
        N.to_csv(REGISTRE, index=False)
    print(f"registre : {len(N)} ligne(s) ajoutee(s)")
    return len(N)


if __name__ == "__main__":
    o = prevoir()
    print(o["date_reference"], o["prix_reference"], o["statut_emission"])
    for h, z in o["horizons"].items():
        q = z["prix_quantiles"]
        print(h, round(z["vol_annualisee"], 3), round(q["0.100"]), "-", round(q["0.900"]), "|", round(q["0.025"]), "-", round(q["0.975"]),
              z.get("p_volatilite_haute"))
