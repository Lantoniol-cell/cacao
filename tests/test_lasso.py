"""Tests du point 19 : donnees factices, sauf le controle de troncature (dataset reel, sans cible)."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cacao.lasso import (Pli, Preparation, benjamini_hochberg, candidates, holm, logit_l1, newey_west, p_bootstrap)

SOURCE = Path(__file__).resolve().parents[1] / "data/processed/dataset_quotidien.parquet"


@pytest.mark.skipif(not SOURCE.exists(), reason="dataset absent")
def test_candidates_sans_futur():
    d = pd.read_parquet(SOURCE)
    X, f = candidates(d)
    # Sans les cibles ni la fin de l'echantillon, le passe doit rester identique.
    t, _ = candidates(d.drop(columns=[c for c in d if c.startswith(("cible_", "passage_"))]).loc[:"2018-06-29"])
    pd.testing.assert_frame_equal(X.loc[:"2018-06-29"], t, check_freq=False)
    assert not any(c.startswith(("cible_", "passage", "saut", "ROBUSTESSE", "GEFS")) for c in f.colonne_brute)
    assert f.famille.nunique() == 8 and f.index.is_unique


def test_preparation_apprise_sur_entrainement():
    a = np.random.default_rng(0).normal(size=(500, 3))
    a = np.column_stack([a, a[:, 0] + 1e-3 * a[:, 1], np.where(np.arange(500) < 300, np.nan, 1.0)])
    p = Preparation(a)
    assert list(p.cols) == [0, 1, 2]  # doublon et serie trop courte ecartes
    z = p.appliquer(np.full((1, 5), 1e6))
    assert np.abs(z).max() < 5        # une valeur extreme est ramenee aux bornes de l'entrainement


def test_retrouve_le_signal_et_rien_dans_le_bruit():
    g = np.random.default_rng(1)
    A = g.normal(size=(2000, 60))
    pli = Pli(A[:1500], 5)
    y = 1.0 * A[:, 3] - 0.5 * A[:, 7] + g.normal(size=2000)
    f = pli.ajuster(y[:1500])
    assert {3, 7} <= set(f["cols"])
    assert np.mean((y[1500:] - pli.prevoir(f, A[1500:])[1]) ** 2) < 0.6 * y[1500:].var()
    b = g.normal(size=2000)
    q = pli.prevoir(pli.ajuster(b[:1500]), A[1500:])[1]
    assert np.mean((b[1500:] - q) ** 2) > 0.97 * b[1500:].var()


def test_ecart_interne():
    for a, b, _, _ in Pli(np.random.default_rng(2).normal(size=(900, 4)), 60).internes:
        assert b[0] - a[-1] - 1 == 60


def test_inference():
    g = np.random.default_rng(3)
    Z = g.normal(size=(5000, 2))
    r = newey_west(Z, 2 * Z[:, 0] + g.normal(size=5000), 5)
    assert abs(r["b"][1] - 2) < 0.05 and abs(r["se"][1] - 1 / np.sqrt(5000)) < 0.002
    assert np.allclose(benjamini_hochberg([0.01, 0.04, np.nan, 0.03]), [0.03, 0.04, np.nan, 0.04], equal_nan=True)
    assert np.allclose(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert p_bootstrap(g.normal(size=1000) + 1, 20)[0] < 0.001


def test_logit_constante_non_penalisee():
    g = np.random.default_rng(4)
    pli = Pli(g.normal(size=(1200, 10)), 5)
    y = (g.random(1200) < .7).astype(int)
    m, _ = logit_l1(pli, y)
    assert abs(m.predict_proba(pli.p.Z)[:, 1].mean() - y.mean()) < 1e-8
