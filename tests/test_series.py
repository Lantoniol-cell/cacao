"""Modeles de la phase 2 : pas de futur, et formules verifiees face a la bibliotheque arch."""
import numpy as np
import pandas as pd
import pytest
from arch import arch_model

from cacao.series import _cumul, choisir_p, diebold_mariano, har_rv, intervalles, parkinson, prevoir_ols, retards, variance_garch

ALEA = np.random.default_rng(42)


@pytest.fixture(scope="module")
def r():
    """Rendements simules, en %, pour tester le code seulement."""
    s, v = np.empty(1600), 2.0
    for t in range(1600):
        s[t] = np.sqrt(v) * ALEA.standard_t(8) * np.sqrt(6 / 8)
        v = .05 + .07 * s[t] ** 2 + .9 * v
    return s


@pytest.mark.parametrize("modele", ["garch", "egarch"])
def test_garch_sans_futur(r, modele):
    a = variance_garch(r, 1200, 20, modele)
    x = r.copy()
    x[1401:] *= 5
    b = variance_garch(x, 1200, 20, modele)
    assert np.allclose(a[:1401], b[:1401]) and not np.allclose(a[1401:], b[1401:])


def test_garch_egal_arch(r):
    f = arch_model(r[:1200], mean="Constant", vol="GARCH", p=1, q=1, dist="t", rescale=False).fit(disp="off", options={"maxiter": 2000})
    v = f.forecast(horizon=20, reindex=False).variance.iloc[-1].mean()
    assert variance_garch(r, 1200, 20, "garch")[1199] == pytest.approx(np.log(np.sqrt(v * 252) / 100), abs=2e-3)


def test_egarch_proche_simulation(r):
    f = arch_model(r[:1200], mean="Constant", vol="EGARCH", p=1, o=1, q=1, dist="t", rescale=False).fit(disp="off", options={"maxiter": 2000})
    g = f.forecast(horizon=20, method="simulation", simulations=20000, reindex=False, random_state=np.random.RandomState(1))
    log_var = np.log(g.simulations.residual_variances[-1]).mean(axis=0)
    attendu = np.log(np.sqrt(np.exp(log_var).mean() * 252) / 100)
    assert variance_garch(r, 1200, 20, "egarch")[1199] == pytest.approx(attendu, abs=1e-2)


def test_retards_et_ols():
    x = np.arange(6.0)
    assert retards(x, 2)[3].tolist() == [3.0, 2.0]
    X = ALEA.normal(size=(300, 2))
    y = 1 + X @ [2.0, -1.0]
    assert np.allclose(prevoir_ols(X, y, 200, np.arange(200, 300)), y[200:])


def test_choix_p_ignore_le_test():
    x = ALEA.normal(size=900)
    y = pd.Series(x).rolling(5).sum().shift(-5).to_numpy()
    z, w = x.copy(), y.copy()
    z[600:], w[600:] = 99, 99
    assert choisir_p(x, y, 595, 5) == choisir_p(z, w, 595, 5)


def test_har_rv_sans_futur():
    h = pd.Series(100 * np.exp(np.abs(ALEA.normal(size=200)) / 50))
    v = parkinson(h, pd.Series(100.0, index=h.index))
    w = v.copy()
    w.iloc[150:] = 1
    assert np.allclose(har_rv(v)[30:150], har_rv(w)[30:150])


def test_intervalles_passe_seulement():
    d = pd.bdate_range("2010-01-01", "2015-12-31")
    o, p = ALEA.normal(size=len(d)), np.zeros(len(d))
    a = intervalles(d, o, p, 5)
    o2 = o.copy()
    o2[d.year == 2015] = 50
    b = intervalles(d, o2, p, 5)
    pd.testing.assert_frame_equal(a, b)
    assert a[d.year < 2013].isna().all().all() and a[d.year == 2013].notna().all().all()


def test_diebold_mariano_sens():
    g = ALEA.normal(size=500)
    assert diebold_mariano(g + 1, 5)[1] < .01 < .99 < diebold_mariano(g - 1, 5)[1]


def test_cumul_racine_unitaire():
    assert _cumul(1.0, 4).tolist() == [0, 1, 2, 3]
    assert np.allclose(_cumul(.9, 5), (1 - .9 ** np.arange(5)) / .1)
