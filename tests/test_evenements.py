"""Etudes d'evenements : fenetres exactes et valeurs p calibrees."""
import numpy as np
import pandas as pd
import pytest
from scipy.stats import spearmanr

from cacao.evenements import (ordinaires, p_moyenne_absolue, p_placebo, rapport_volatilite, reaction, seance_zero,
                              spearman_permutation)

AXE = pd.bdate_range("2010-01-01", periods=900)
R = pd.Series(np.random.default_rng(42).normal(size=900), index=AXE)  # simule, pour tester le code


def test_seance_zero():
    assert AXE[seance_zero(AXE, "2010-01-09")] == pd.Timestamp("2010-01-11")  # samedi
    assert AXE[seance_zero(AXE, "2010-01-12")] == pd.Timestamp("2010-01-12")
    assert AXE[seance_zero(AXE, "2010-01-15", True)] == pd.Timestamp("2010-01-18")  # vendredi, apres cloture


def test_reaction_recalculee():
    i, x = 500, R.to_numpy()
    attendu = (x[i:i + 4].sum() - 4 * x[i - 255:i - 5].mean()) / (x[i - 65:i - 5].std(ddof=1) * 2)
    assert reaction(R, 3).iloc[i] == pytest.approx(attendu)


def test_rapport_volatilite_recalcule():
    i, x = 500, R.to_numpy()
    assert rapport_volatilite(R).iloc[i] == pytest.approx(np.log(x[i + 2:i + 22].std(ddof=1) / x[i - 25:i - 5].std(ddof=1)))


def test_ordinaires():
    o = ordinaires(30, [10])
    assert not o[5:16].any() and o[4] and o[16]


def test_valeurs_p():
    ref = np.random.default_rng(0).normal(size=5000)
    assert p_placebo(1.96, ref) == pytest.approx(.05, abs=.01)
    assert p_moyenne_absolue(np.full(30, 3.0), ref, 500) < .01
    assert .01 < p_moyenne_absolue(np.random.default_rng(5).normal(size=40), ref, 500) < .99


def test_spearman():
    a = np.random.default_rng(7)
    x = a.normal(size=45)
    y = -.5 * x + a.normal(size=45)
    s = spearmanr(x, y)
    rho, p = spearman_permutation(x, y)
    assert rho == pytest.approx(s.statistic) and p == pytest.approx(s.pvalue, abs=.01)
