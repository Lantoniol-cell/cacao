"""Donnees du site (protocole, point 27) : pas de futur, pas de serie quotidienne Bloomberg."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cacao.series import intervalles

OUT = Path(__file__).resolve().parents[1] / "outputs/metriques"


def test_bornes_sans_futur():
    dates = pd.bdate_range("2010-01-01", "2016-12-30")
    z = np.random.default_rng(42).normal(size=len(dates))
    a = intervalles(dates, z, np.zeros(len(z)), 20)
    faux = np.where(dates.year == 2016, 1e6, z)
    pd.testing.assert_frame_equal(a, intervalles(dates, faux, np.zeros(len(z)), 20))


@pytest.mark.skipif(not (OUT / "v2_site_trajectoires.csv").exists(), reason="sorties absentes")
def test_trajectoires_publiables():
    t = pd.read_csv(OUT / "v2_site_trajectoires.csv", parse_dates=["origine", "cible"])
    assert set(t.columns) == {"horizon", "origine", "prix_origine", "prevision", "ajuste", "bas80", "haut80", "bas95", "haut95", "cible"}
    assert (t.cible > t.origine).all()
    k = t.dropna(subset=["bas80"])
    assert ((k.bas95 <= k.bas80) & (k.bas80 <= k.haut80) & (k.haut80 <= k.haut95)).all()
    r = pd.read_parquet(OUT / "lasso_predictions.parquet").query("cible == 'rendement'").set_index(["horizon", "date"]).ols
    v = t.prix_origine * np.exp(r.reindex(pd.MultiIndex.from_frame(t[["horizon", "origine"]])).to_numpy())
    assert np.abs(v - t.prevision).max() < .11  # prix arrondis a 0,1


@pytest.mark.skipif(not (OUT / "v2_phase4_evenements.csv").exists(), reason="sorties absentes")
def test_pas_de_rendement_bloomberg():
    c = pd.read_csv(OUT / "v2_phase4_evenements.csv", nrows=1).columns
    assert not [x for x in c if x.startswith("rendement_") or x in ("avant_5", "apres_0_20")]
    assert not (OUT / "v2_phase4_icco.csv").exists()
