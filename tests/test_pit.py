"""Regles point-in-time : rien n'est visible avant sa publication."""
import pandas as pd
import pytest

from cacao.pit import RETARDS_CFTC, aligner, publication_cftc, table, vue

J = pd.Timestamp


def editions() -> pd.DataFrame:
    """Campagne observee en fin septembre, publiee trois fois ; les valeurs sont fictives."""
    return pd.DataFrame({"serie": "s", "observe_le": [J("2020-09-30")] * 2 + [J("2021-09-30"), J("2020-09-30")],
                         "disponible_le": pd.to_datetime(["2020-10-10", "2021-01-10", "2021-10-10", "2021-12-10"]),
                         "valeur": [1.0, 2.0, 3.0, 4.0]})


def test_jour_de_publication_exclu():
    t = editions()
    assert vue(t, "2020-10-10").empty and vue(t, "2020-10-11")["s"] == 1.0


def test_revision_visible_seulement_apres_publication():
    t = editions()
    assert vue(t, "2021-01-10")["s"] == 1.0 and vue(t, "2021-01-11")["s"] == 2.0


def test_revision_du_passe_ne_cache_pas_la_valeur_recente():
    assert vue(editions(), "2022-01-01")["s"] == 3.0


def test_aligner_egal_vue():
    t, axe = editions(), pd.bdate_range("2020-10-01", "2022-02-01")
    a = aligner(t, axe, 10_000)["s"]
    for d in axe:
        v = vue(t, d)
        assert (pd.isna(a[d]) and v.empty) or a[d] == v["s"]


def test_futur_modifie_sans_effet():
    t, axe = editions(), pd.bdate_range("2020-10-01", "2021-10-08")
    u = t.copy()
    u.loc[u["disponible_le"] >= axe[-1], "valeur"] = 999.0
    pd.testing.assert_frame_equal(aligner(t, axe, 10_000), aligner(u, axe, 10_000))


def test_disponible_avant_observe_refuse():
    with pytest.raises(ValueError):
        table(pd.Series([1.0], index=[J("2020-01-10")]), [J("2020-01-09")], "s")


@pytest.mark.parametrize("rapport,prevu", [  # dates initialement prevues, calendrier officiel CFTC 2025
    ("2025-09-30", "2025-10-03"), ("2025-11-10", "2025-11-14"), ("2025-11-25", "2025-12-01"),
    ("2025-12-23", "2025-12-29"), ("2021-06-15", "2021-06-21")])
def test_calendrier_normal_cftc(rapport, prevu):
    assert publication_cftc(pd.DatetimeIndex([rapport]), retards=False)[0] == J(prevu)


def test_retard_officiel_applique_et_jamais_en_avance():
    r = pd.read_csv(RETARDS_CFTC, parse_dates=["date_rapport", "publie_le"])
    i = pd.DatetimeIndex(r["date_rapport"])
    assert (publication_cftc(i) == pd.DatetimeIndex(r["publie_le"])).all()
    assert (publication_cftc(i) >= publication_cftc(i, retards=False)).all()
