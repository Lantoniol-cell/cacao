"""Previsions mensuelles : pas de futur, regression exacte, signal retrouve."""
import numpy as np
import pandas as pd
import pytest

from cacao.fondamentaux import ecart_valeur, prevoir, simple


@pytest.fixture
def jeu():
    """Donnees simulees, pour tester le code seulement."""
    a, n = np.random.default_rng(42), 200
    i = pd.date_range("2006-01-31", periods=n, freq="ME")
    r = pd.Series(a.normal(0, .08, n), index=i)
    d = pd.DataFrame({k: a.normal(size=n) for k in ("solde", "pluie", "oni", "pente")}, index=i)
    return d.assign(prix=2000 * np.exp(r.cumsum()), ratio=np.exp(a.normal(3.7, .1, n))), r


def test_simple():
    a = np.random.default_rng(1)
    x, y = a.normal(size=50), a.normal(size=50)
    b = np.polyfit(x, y, 1)
    assert simple(x, y, .7) == pytest.approx(np.polyval(b, .7))
    assert np.isnan(simple(x[:20], y[:20], .7)) and np.isnan(simple(x, y, np.nan))


@pytest.mark.parametrize("h", [3, 12])
def test_pas_de_futur(jeu, h):
    d, r = jeu
    t = 120
    d2, r2 = d.copy(), r.copy()
    d2.iloc[t + 1:] = d2.iloc[t + 1:] * 3 + 1
    r2.iloc[t + 1:] = 5.0
    a, b = (prevoir(*z, h).set_index("date").drop(columns="obs") for z in ((d, r), (d2, r2)))
    assert np.allclose(a.loc[:d.index[t]], b.loc[:d.index[t]]) and not np.allclose(a.loc[d.index[t + h + 1]:], b.loc[d.index[t + h + 1]:])


def test_cible(jeu):
    d, r = jeu
    p = prevoir(d, r, 3).set_index("date")
    t = d.index[100]
    assert p.loc[t, "obs"] == pytest.approx(r.iloc[101:104].sum())


def test_signal_retrouve(jeu):
    d, r = jeu
    r = r * .3 + .05 * d["solde"].shift(1).fillna(0)
    p = prevoir(d, r, 1).dropna()
    assert ((p.obs - p.solde) ** 2).sum() < .5 * ((p.obs - p.moyenne) ** 2).sum()


def test_ecart_valeur():
    q = np.linspace(20, 50, 60)
    e = ecart_valeur(1e5 / q, q, 59)
    assert np.allclose(e, 0, atol=1e-9) and np.isnan(ecart_valeur(1e5 / q, q, 10)).all()
