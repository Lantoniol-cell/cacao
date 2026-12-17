"""Hybrides : poids exacts, contraintes respectees, aucun futur."""
import numpy as np
import pandas as pd
import pytest

from cacao.hybride import combiner, poids_inverse, poids_optimaux


@pytest.fixture
def jeu():
    """Previsions simulees, pour tester le code seulement."""
    a, axe = np.random.default_rng(42), pd.bdate_range("2010-01-01", "2016-12-30")
    y = a.normal(size=len(axe))
    return pd.DataFrame({"date": axe, "obs": y, "a": y + a.normal(0, 1, len(y)), "b": y + a.normal(0, 2, len(y)),
                         "c": a.normal(0, 3, len(y))}), axe


def test_poids(jeu):
    g, _ = jeu
    F, y = g[["a", "b"]].to_numpy(), g["obs"].to_numpy()
    i, o = poids_inverse(F, y), poids_optimaux(F, y)
    s = np.cov((F - y[:, None]).T, bias=True) + np.outer(*[(F - y[:, None]).mean(axis=0)] * 2)
    exact = (s[1, 1] - s[0, 1]) / (s[0, 0] + s[1, 1] - 2 * s[0, 1])  # solution fermee a deux membres
    assert i.sum() == pytest.approx(1) and i[0] == pytest.approx(.8, abs=.02)
    assert o[0] == pytest.approx(exact, abs=1e-4)


def test_coin():
    y = np.random.default_rng(1).normal(size=500)
    w = poids_optimaux(np.column_stack([y + .1 * y, 5 + 3 * y]), y)
    assert w == pytest.approx([1, 0], abs=1e-6)


def test_pas_de_futur(jeu):
    g, axe = jeu
    h, g2 = 20, g.copy()
    debut = axe.searchsorted(pd.Timestamp("2015-01-01"))
    g2.loc[debut - h:, "obs"] = 9.0  # cibles non connues au 1er janvier 2015
    (p, w), (p2, w2) = (combiner(z, ["a", "b", "c"], h, axe) for z in (g, g2))
    k = ["moyenne_simple", "erreur_inverse", "poids_optimaux"]
    avant = (p["date"] < "2016-01-01").to_numpy()
    assert np.allclose(p[k][avant], p2[k][avant]) and not np.allclose(p[k][~avant], p2[k][~avant])
    assert np.allclose(w[["a", "b", "c"]].sum(axis=1), 1)


def test_membre_tardif(jeu):
    g, axe = jeu
    g = g.copy()
    g.loc[g["date"] < "2012-01-01", "c"] = np.nan
    w = combiner(g, ["a", "b", "c"], 5, axe)[1].query("hybride == 'moyenne_simple'").set_index("annee")
    assert np.isnan(w.loc[2014, "c"]) and w.loc[2014, "a"] == .5 and w.loc[2015, "c"] == pytest.approx(1 / 3)
