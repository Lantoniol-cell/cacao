"""Regimes : filtre sans futur, vraisemblance egale a statsmodels, ruptures retrouvees."""
import itertools

import numpy as np
import pytest
from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression

from cacao.regimes import Markov, densites, filtrer, lisser, ruptures, stationnaire

P = np.array([[.98, .02], [.05, .95]])


@pytest.fixture(scope="module")
def simule():
    """Rendements simules, pour tester le code seulement."""
    a = np.random.default_rng(42)
    s = np.zeros(3000, int)
    for t in range(1, 3000):
        s[t] = s[t - 1] if a.random() < P[s[t - 1], s[t - 1]] else 1 - s[t - 1]
    return np.array([1.0, 3.0])[s] * a.standard_t(8, 3000) * np.sqrt(6 / 8), s


def test_vraisemblance_egale_statsmodels(simule):
    r = simule[0][:800]
    m = MarkovRegression(r, k_regimes=2, trend="c", switching_trend=False, switching_variance=True)
    # parametres statsmodels : p[0->0], p[1->0], constante, variances
    f = m.smooth([P[0, 0], P[1, 0], .1, 1.0, 9.0])
    D = densites((r - .1)[:, None], np.array([1.0, 3.0]), 1e7)  # Student -> normale
    F, ll = filtrer(D, P)
    assert ll.sum() == pytest.approx(f.llf, abs=1e-2)
    assert np.allclose(F, f.filtered_marginal_probabilities, atol=1e-4)
    assert np.allclose(lisser(F, P), f.smoothed_marginal_probabilities, atol=1e-4)


def test_parametres_retrouves(simule):
    r, s = simule
    m = Markov(2).ajuster(r)
    assert np.allclose(m.sig, [1, 3], rtol=.12) and abs(m.P[0, 0] - .98) < .01 and abs(m.P[1, 1] - .95) < .03
    ideal = filtrer(densites(r[:, None], np.array([1.0, 3.0]), 8), P)[0]  # vrais parametres
    juste = [((F[:, 1] > .5) == s).mean() for F in (m.filtre(r)[0], ideal)]
    assert juste[0] > juste[1] - .01


def test_filtre_sans_futur(simule):
    r = simule[0].copy()
    m = Markov(2, ar=True).ajuster(r[:1000])
    a = m.filtre(r)[0]
    r2 = r.copy()
    r2[1500:] *= 4
    b = m.filtre(r2)[0]
    assert np.allclose(a[:1500], b[:1500]) and not np.allclose(a[1500:], b[1500:])


def test_previsions_par_transition():
    m = Markov(2, ar=True)
    m.c, m.phi, m.sig, m.P = np.array([.1, -.2]), .3, np.array([1.0, 3.0]), P
    F, r = np.array([[1.0, 0.0]]), np.array([.5])
    q1, q2 = np.array([1, 0]) @ P, np.array([1, 0]) @ P @ P
    e1 = q1 @ m.c + .3 * .5
    assert m.rendement(r, F, 2)[0] == pytest.approx(e1 + q2 @ m.c + .3 * e1)
    v = np.mean([np.exp(q @ np.log([1.0, 9.0])) for q in (q1, q2)])
    assert m.log_volatilite(F, 2)[0] == pytest.approx(np.log(np.sqrt(v * 252) / 100))
    assert np.allclose(stationnaire(P), [5 / 7, 2 / 7])


def test_ruptures_retrouvees_et_optimales():
    a = np.random.default_rng(1)
    y = np.r_[a.normal(0, 1, 60), a.normal(3, 1, 50), a.normal(1, 1, 70)]
    d = ruptures(y)
    assert d["lwz"] == 2 and abs(d["dates"][2][0] - 60) <= 2 and abs(d["dates"][2][1] - 110) <= 3
    z = y[40:90]
    f = lambda i, j: ((z[i:j] - z[i:j].mean()) ** 2).sum()
    force = min(f(0, i) + f(i, j) + f(j, 50) for i, j in itertools.combinations(range(51), 2) if i >= 10 and j - i >= 10 and 50 - j >= 10)
    assert ruptures(z, mini=10)["sse"][2] == pytest.approx(force)


def test_pas_de_rupture_dans_du_bruit():
    assert ruptures(np.random.default_rng(3).normal(size=200))["lwz"] == 0
