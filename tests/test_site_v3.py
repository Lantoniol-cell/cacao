"""Tests de la V3 du site (paquet cacao.v3, pages Quarto, donnees publiees).

Lancer depuis la racine du projet :  .venv/Scripts/python.exe -m pytest -q tests/test_site_v3.py
Les tests du site rendu (docs/) supposent un rendu Quarto prealable (scripts/40_actualiser_marche.py ou quarto render).
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
sys.path.insert(0, str(RACINE / "site_v2"))

from cacao.v3 import prevision, registres  # noqa: E402
from cacao.v3.config import DONNEES_SITE, LABOS, REGISTRE, SORTIE  # noqa: E402
from cacao.v3.public import prix_publics, sauts  # noqa: E402
from cacao.v3.seances import ouverture_premiere_seance, seance_n  # noqa: E402

DOCS = RACINE / "docs"


def js(nom):
    return json.loads((DONNEES_SITE / nom).read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";"))


# --------------------------------------------------------------------------- calendrier ICE
def test_seances_et_jours_feries():
    assert seance_n("2026-12-18", 1).date().isoformat() == "2026-12-21"
    assert seance_n("2026-12-18", 5).date().isoformat() == "2026-12-28"  # 25 decembre ferie
    assert seance_n("2026-12-31", 1).date().isoformat() == "2027-01-04"  # 1er janvier ferie, week-end
    assert seance_n("2026-07-02", 1).date().isoformat() == "2026-07-06"  # 3 juillet : 4 juillet observe (samedi)


def test_ouverture_premiere_seance_utc():
    assert pd.Timestamp(ouverture_premiere_seance("2026-12-18")) == pd.Timestamp("2026-12-21T09:45Z")  # 4 h 45 a New York, hiver
    assert pd.Timestamp(ouverture_premiere_seance("2026-07-06")) == pd.Timestamp("2026-07-07T08:45Z")  # heure d'ete


# --------------------------------------------------------------------------- statuts d'emission
def test_statuts():
    prix = prix_publics()
    ref = "2026-12-17"
    assert registres.statut(pd.Timestamp("2026-12-17T22:00Z"), ref, 1, prix) == "prospective"
    assert registres.statut(pd.Timestamp("2026-12-18T12:00Z"), ref, 1, prix) == "horizon entame"
    assert registres.statut(pd.Timestamp("2026-12-19T01:29Z"), ref, 1, prix) == "retrospective"
    assert registres.statut(pd.Timestamp("2026-12-19T01:29Z"), ref, 5, prix) == "horizon entame"


# --------------------------------------------------------------------------- registre
def test_registre_ajout_seul(tmp_path, monkeypatch):
    f = tmp_path / "r.csv"
    monkeypatch.setattr(prevision, "REGISTRE", f)
    a = pd.DataFrame({"id": ["A", "B"], "emis_le_utc": ["t0", "t0"], "x": [1, 2]})
    assert prevision.ajouter_au_registre(a) == 2
    b = pd.DataFrame({"id": ["B", "C"], "emis_le_utc": ["t1", "t1"], "x": [99, 3]})
    assert prevision.ajouter_au_registre(b) == 1
    r = pd.read_csv(f)
    assert list(r["id"]) == ["A", "B", "C"]
    assert r.set_index("id").loc["B", "x"] == 2 and r.set_index("id").loc["B", "emis_le_utc"] == "t0"


def test_registre_v3_jamais_antidate():
    r = pd.read_csv(REGISTRE)
    assert r["id"].is_unique
    for _, x in r.iterrows():
        emis = pd.Timestamp(x["emis_le_utc"])
        assert emis > pd.Timestamp(x["date_reference"]).tz_localize("UTC")
        assert (x["statut_emission"] == "prospective") == (emis < pd.Timestamp(ouverture_premiere_seance(x["date_reference"])))


def test_prevision_courante_coherente_avec_registre():
    p = json.loads((SORTIE / "prevision_courante.json").read_text(encoding="utf-8"))
    r = pd.read_csv(REGISTRE)
    lignes = r[r["date_reference"] == p["date_reference"]]
    assert len(lignes) == 6
    assert (lignes["emis_le_utc"] == p["genere_le_utc"]).all()  # la page affiche l'heure d'emission enregistree
    for z in p["horizons"].values():
        q = z["prix_quantiles"]
        assert q["0.025"] < q["0.100"] < q["0.500"] < q["0.900"] < q["0.975"]
        assert abs(z["p_hausse"] - .5) < .05  # aucune derive
        for k, v in z["p_franchissement"].items():
            assert v["l_un_ou_l_autre"] >= z["p_terminal"][k]["absolu"] - 1e-9  # toucher >= terminer au-dela


def test_emission_sautee_si_deja_faite_ou_cours_anciens():
    spec = importlib.util.spec_from_file_location("actualiser_v3", RACINE / "scripts" / "41_actualiser_v3.py")
    act = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(act)
    oui, motif = act.faut_il_prevoir(pd.Timestamp("2026-12-20T20:00Z").to_pydatetime())
    assert not oui and "deja emise" in motif
    oui, motif = act.faut_il_prevoir(pd.Timestamp("2027-01-10T20:00Z").to_pydatetime())
    assert not oui and "trop anciens" in motif


# --------------------------------------------------------------------------- regle des sauts d'echeance
def test_regle_sauts_reproduit_la_base():
    d = pd.read_parquet(RACINE / "data" / "processed" / "dataset_quotidien.parquet", columns=["saut_echeance"])
    a = set(d.index[d["saut_echeance"].fillna(False).astype(bool)])
    s = sauts(prix_publics())
    b = set(s.index[s & (s.index <= d.index.max())])
    assert len(a) == 106 and a == b
    assert pd.Timestamp("2026-12-15") in set(s.index[s])


# --------------------------------------------------------------------------- chiffres affiches
def test_inventaire_499_tests():
    c = js("donnees_labo.js")["chiffres"]
    assert (c["tests"], c["retenus"], c["remplaces"], c["non_robustes"], c["negatifs"]) == (499, 9, 1, 3, 486)


def test_p7_chiffres_verifies():
    m = pd.read_csv(LABOS / "risk_m2_scores.csv").query("serie == 'negociable' and evenement == 'volhaute20'").set_index("methode")
    assert round(1 - m.loc["moteur", "brier"] / m.loc["freq_3ans", "brier"], 2) == .56
    assert round(1 - m.loc["moteur", "brier"] / m.loc["persistance_A2", "brier"], 2) == .17
    d = pd.read_csv(LABOS / "risk_decisions.csv").set_index("test")
    assert d.loc["P7", "p_holm"] < .05 and d.loc["P11", "p_holm"] == pytest.approx(.055, abs=.001)


def test_touche_contre_terminal_38_19():
    m = pd.read_csv(LABOS / "risk_m2_scores.csv").query("serie == 'negociable' and methode == 'moteur'").set_index("evenement")
    assert round(m.loc["touche20_0.1", "frequence_observee"], 2) == .38
    assert round(m.loc["abs20_0.1", "frequence_observee"], 2) == .19


def test_aucune_serie_bloomberg_quotidienne():
    """Londres : seuls des agregats (pas de serie datee de plus de 60 points)."""
    def longues(x):
        if isinstance(x, list):
            return len(x) > 60 or any(longues(y) for y in x)
        if isinstance(x, dict):
            return any(longues(y) for y in x.values())
        return False
    assert not longues(js("donnees_risque.js")["londres"])


def test_labos_declares_tous_copies():
    cfg = json.loads((RACINE / "config" / "labos.json").read_text(encoding="utf-8"))
    for lab in cfg["labos"]:
        for f in lab["fichiers"]:
            assert (LABOS / (lab["prefixe"] + f)).exists(), f
        for f in lab.get("sans_prefixe", []):
            assert (LABOS / f).exists(), f


# --------------------------------------------------------------------------- generateur de pages
def test_generateur_reperes_et_ajouts():
    import _generer as G
    for nom in G.AJOUTS:
        for l in (0, 1):
            G.page(nom, l)  # leve une erreur si un repere manque
    G.AJOUTS["essai"] = [("avant", ("## Titre absent", "## Missing title"), ("x", "x"))]
    try:
        with pytest.raises(ValueError):
            G.ajouter("essai", "## Autre\n", 0)
    finally:
        del G.AJOUTS["essai"]


def test_pages_dynamiques_non_gelees():
    import _generer as G
    for nom in G.DYNAMIQUES:
        assert "freeze: false" in G.page(nom, 0).split("---")[1], nom


# --------------------------------------------------------------------------- site rendu (docs/)
PAGES = sorted(DOCS.glob("*.html")) + sorted((DOCS / "en").glob("*.html"))
rendu = pytest.mark.skipif(not (DOCS / "previsions.html").exists(), reason="site non rendu")


@rendu
def test_pages_nouvelles_presentes():
    for d in (DOCS, DOCS / "en"):
        for n in ("previsions", "laboratoire", "suivi", "anticipations"):
            assert (d / f"{n}.html").exists()


@rendu
@pytest.mark.parametrize("page", PAGES, ids=[str(p.relative_to(DOCS)) for p in PAGES])
def test_liens_et_scripts(page):
    s = page.read_text(encoding="utf-8")
    for h in re.findall(r'href="(\./)?([a-z_]+\.html)(#[^"]*)?"', s):
        assert (page.parent / h[1]).exists(), f"lien casse {h[1]} dans {page.name}"
    for h in re.findall(r'src="((?:\.\./)?v3/[^"]+)"', s):
        assert (page.parent / h).exists(), f"script manquant {h}"
    assert ":::" not in s, f"bloc Markdown non interprete dans {page.name}"


@rendu
def test_ancres_internes():
    for d in (DOCS, DOCS / "en"):
        for n in ("previsions", "laboratoire", "suivi", "anticipations", "index", "fondamentaux"):
            s = (d / f"{n}.html").read_text(encoding="utf-8")
            ids = set(re.findall(r'id="([^"]+)"', s))
            for a in re.findall(r'href="#([^"]+)"', s):
                if a not in ("", "quarto-document-content"):
                    assert a in ids, f"ancre #{a} absente de {d.name}/{n}"


@rendu
def test_registre_publie_identique():
    assert (DOCS / "v3" / "donnees" / "registre_v3.csv").read_bytes() == REGISTRE.read_bytes()
    assert not list((DOCS / "v3").glob("*.scss"))


@rendu
def test_pas_de_texte_non_traduit_en_anglais():
    for n in ("previsions", "laboratoire", "suivi", "anticipations"):
        s = (DOCS / "en" / f"{n}.html").read_text(encoding="utf-8")
        corps = s[s.find("<main"):s.find("</main>")]
        for mot in ("Prévision", "séance", "probabilité", "échéance"):
            assert mot not in corps, f"{mot} dans en/{n}"
