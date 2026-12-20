"""Etape 2 : audit des registres existants et evaluation des previsions arrivees a echeance.

Ne modifie aucun registre. Lit :
- registre/registre_v3.csv (V3, ajout seul) ;
- copies des registres des laboratoires (data/labos) : cacao-lab, laboratoire avance, cacao-risk-engine.
Classe chaque prevision selon le moment de son emission :
- "prospective" : emise avant l'ouverture de la 1re seance de l'horizon ;
- "horizon entame" : emise apres cette ouverture mais avant l'echeance ;
- "retrospective" : emise apres l'echeance (resultat deja connu au moment de l'emission).
Seules les previsions "prospective" entrent dans le tableau de bord des performances.
Sortie : sortie/registre_evalue.csv, sortie/audit_registres.csv
"""
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from cacao.v3.config import LABOS, REGISTRE, SORTIE
from cacao.v3.public import prix_publics
from cacao.v3.seances import ouverture_premiere_seance, seance_n

QP = ["0.025", "0.050", "0.100", "0.250", "0.500", "0.750", "0.900", "0.950", "0.975"]
# Dates d'emission des registres des laboratoires : champ genere_le_utc quand il existe, sinon date de
# derniere ecriture du fichier (borne superieure de l'emission), relevee le 2026-12-20.
EMISSION_LAB = {"cacao-lab": "2026-12-18T00:19:02Z", "cacao-lab (serie negociable)": "2026-12-18T23:59:35Z"}


def statut(emis: pd.Timestamp, ref, h: int, prix: pd.DataFrame) -> str:
    ouv = pd.Timestamp(ouverture_premiere_seance(ref))
    apres = prix.index[prix.index > pd.Timestamp(ref)]
    ech = apres[h - 1] if len(apres) >= h else seance_n(ref, h)
    # cloture de l echeance : 13 h 30 a New York = 18 h 30 UTC en hiver, 17 h 30 UTC en ete ; on retient 17 h 30,
    # ce qui ne peut que classer davantage de previsions en retrospective (jamais l inverse)
    fin = pd.Timestamp(ech.date()).tz_localize("UTC") + pd.Timedelta(hours=17, minutes=30)
    if emis < ouv:
        return "prospective"
    return "retrospective" if emis >= fin else "horizon entame"


def lire_registres(prix: pd.DataFrame) -> pd.DataFrame:
    L = []
    if REGISTRE.exists():
        v = pd.read_csv(REGISTRE)
        for _, r in v.iterrows():
            L.append({"registre": "V3 (site)", "id": r["id"], "emis_le_utc": r["emis_le_utc"], "date_reference": r["date_reference"],
                      "horizon": int(r["horizon_seances"]), "modele": r["modele"], "version": r["version_modele"],
                      "prix_reference": r["prix_reference"], "echeance_estimee": r["echeance_estimee"], **{f"q{k}": r.get(f"q{k}") for k in QP},
                      "p_abs_0.05": r.get("p_abs_0.05"), "p_touche_0.05": r.get("p_touche_0.05"), "p_volatilite_haute": r.get("p_volatilite_haute")})
    k = pd.read_csv(LABOS / "risk_prospective.csv")
    for _, r in k.iterrows():
        L.append({"registre": "cacao-risk-engine", "id": f"RE-{r['date_reference']}-h{int(r['horizon_seances']):02d}-{r['modele'][:5]}",
                  "emis_le_utc": r["genere_le_utc"].replace(":00Z", ":00Z"), "date_reference": r["date_reference"], "horizon": int(r["horizon_seances"]),
                  "modele": r["modele"], "version": "risk-engine 07_moteur_public", "prix_reference": r["prix_reference"],
                  **{f"q{q}": r.get(f"q{q}") for q in QP}, "p_abs_0.05": r.get("p_abs_0.05"), "p_touche_0.05": r.get("p_touche_0.05"),
                  "p_volatilite_haute": r.get("p_volatilite_haute")})
    a = pd.read_csv(LABOS / "avance_prospective.csv")
    for _, r in a.iterrows():
        L.append({"registre": "laboratoire avance", "id": f"AV-{r['date_reference']}-h{int(r['horizon_seances']):03d}-{r['modele'][:8]}",
                  "emis_le_utc": r["genere_le_utc"], "date_reference": r["date_reference"], "horizon": int(r["horizon_seances"]),
                  "modele": r["modele"], "version": r["statut_validation"], "prix_reference": r["prix_reference"],
                  "q0.025": r["prix_q025"], "q0.100": r["prix_q100"], "q0.250": r["prix_q250"], "q0.500": r["prix_q500"],
                  "q0.750": r["prix_q750"], "q0.900": r["prix_q900"], "q0.975": r["prix_q975"]})
    for nom, f in (("cacao-lab", "lab_prospectif.csv"), ("cacao-lab (serie negociable)", "lab_prospectif_negociable.csv")):
        c = pd.read_csv(LABOS / f)
        for _, r in c.iterrows():
            L.append({"registre": nom, "id": f"LAB-{r['date']}-{r['cible'][:3]}-h{int(r['horizon']):03d}-{r['modele']}",
                      "emis_le_utc": EMISSION_LAB[nom], "date_reference": r["date"], "horizon": int(r["horizon"]),
                      "modele": f"{r['modele']} ({r['cible']}, prevision ponctuelle)", "version": "cacao-lab", "prix_reference": r["prix_du_jour"]})
    R = pd.DataFrame(L)
    R["statut"] = [statut(pd.Timestamp(e), d, h, prix) for e, d, h in zip(R.emis_le_utc, R.date_reference, R.horizon)]
    return R


def evaluer(R: pd.DataFrame, prix: pd.DataFrame) -> pd.DataFrame:
    obs, ech, dans80, dans95, perte, touche5 = [], [], [], [], [], []
    for _, r in R.iterrows():
        apres = prix[prix.index > pd.Timestamp(r.date_reference)]
        h = int(r.horizon)
        if len(apres) < h or pd.isna(r.get("q0.500")):
            for x in (obs, ech, dans80, dans95, perte, touche5):
                x.append(np.nan)
            continue
        p = float(apres.Close.iloc[h - 1])
        ech.append(str(apres.index[h - 1].date()))
        obs.append(p)
        dans80.append(float(r["q0.100"] <= p <= r["q0.900"]))
        dans95.append(float(r["q0.025"] <= p <= r["q0.975"]))
        qs = [(float(k), r[f"q{k}"]) for k in QP if pd.notna(r.get(f"q{k}"))]
        perte.append(np.mean([max(t * (p - v), (t - 1) * (p - v)) for t, v in qs]) / r.prix_reference)
        b = apres.iloc[:h]
        ok = (b.High > b.Low)
        hi, lo = b.High[ok].max(), b.Low[ok].min()
        touche5.append(float((max(hi, b.Close.max()) >= 1.05 * r.prix_reference) or (min(lo, b.Close.min()) <= .95 * r.prix_reference)))
    R = R.copy()
    R["echeance_observee"], R["prix_observe"], R["dans_80"], R["dans_95"], R["perte_quantile_rel"], R["touche_5pct"] = ech, obs, dans80, dans95, perte, touche5
    return R


def main():
    prix = prix_publics()
    R = evaluer(lire_registres(prix), prix)
    SORTIE.mkdir(exist_ok=True)
    R.to_csv(SORTIE / "registre_evalue.csv", index=False)
    A = R.groupby(["registre", "statut"]).agg(previsions=("id", "count"), reference_min=("date_reference", "min"),
                                               reference_max=("date_reference", "max"), emission=("emis_le_utc", "min"),
                                               evaluees=("prix_observe", "count")).reset_index()
    A.to_csv(SORTIE / "audit_registres.csv", index=False)
    print(A.to_string())


if __name__ == "__main__":
    main()
