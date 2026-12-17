"""LASSO puis OLS en validation chronologique (protocole, point 19).

Tout pretraitement est appris sur l'entrainement seul, y compris dans les decoupes internes.
"""
import warnings

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq
from scipy.special import expit
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression, lasso_path
from sklearn.metrics import log_loss
from sklearn.model_selection import TimeSeriesSplit
from sklearn.svm import l1_min_c

from cacao.meteo import anomalie_passee

GRAINE = 42
COUVERTURE, CORR_MAX, N_LAMBDA, EPS, N_INTERNES = 0.70, 0.95, 60, 1e-2, 5
MARCHES = {"dx_y_nyb": "marche_finance", "ng_f": "couts_production", "eurusd_x": "couts_production",
           "ghs_x": "couts_production", "idr_x": "couts_production", "ngn_x": "couts_production",
           "brl_x": "couts_production", "pen_x": "couts_production", "barn_sw": "demande_substituts",
           "hsy": "demande_substituts", "mdlz": "demande_substituts", "nesn_sw": "demande_substituts",
           "lisn_sw": "demande_substituts", "lisp_sw": "demande_substituts"}


def candidates(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Variables candidates et leur fiche (famille, colonne brute, bloc). Passe uniquement."""
    X, fiche = {}, []

    def mettre(nom, serie, famille, brut, bloc="facteur"):
        X[nom] = serie
        fiche.append((nom, famille, brut, bloc))

    p = np.log(d["cacao_close"])
    r = p.diff()
    for n in (1, 5, 20, 60, 120):
        mettre(f"cacao_r{n}", p.diff(n), "marche_finance", "cacao_close", "passe_cacao")
    for n in (5, 20, 60):
        mettre(f"cacao_logvol{n}", np.log(r.rolling(n).std() * np.sqrt(252)), "marche_finance", "cacao_close", "passe_cacao")
    v = d["cacao_volume"].rolling(21).mean()
    mettre("cacao_volume_ecart", v / v.shift(1).rolling(252, min_periods=126).mean() - 1,
           "marche_finance", "cacao_volume", "passe_cacao")
    for n in (20, 60):
        for c, f in MARCHES.items():
            mettre(f"{c}_r{n}", np.log(d[c]).diff(n), f, c)
        # Le petrole est passe sous zero en 2020 : variation relative, pas de logarithme.
        mettre(f"cl_f_v{n}", (d["cl_f"] - d["cl_f"].shift(n)) / d["cl_f"].shift(n).abs(), "couts_production", "cl_f")
        for c in ("tnx", "irx"):
            mettre(f"{c}_d{n}", d[c].diff(n), "marche_finance", c)
    for c in d.columns:
        if c.startswith("NASA_"):
            mettre(f"{c}_a30", anomalie_passee(d[c].rolling(30, min_periods=20).mean()), "climat", c)
        elif c.startswith(("ERA5_ANOM", "CHIRPS_ANOM")):
            mettre(c, d[c], "climat", c)
        elif c.startswith("FEUX_"):
            mettre(f"{c}_a30", anomalie_passee(np.log1p(d[c].rolling(30, min_periods=20).sum())), "biodiversite", c)
        elif c.startswith("FAO_"):
            f = "production_offre" if "PRODUCTION" in c else "biodiversite"
            mettre(f"{c}_a", np.log(d[c].where(d[c] > 0)).diff(252), f, c)
        elif c.startswith("GDELT_EV_"):
            x = d[c] / d[c].shift(1).rolling(252, min_periods=126).mean() - 1 if "PART" in c else d[c]
            mettre(c, x, "geopolitique", c)
        elif c.startswith("GPR_GPRD"):
            mettre(f"{c}_m20", np.log(d[c].where(d[c] > 0)).rolling(20, min_periods=15).mean(), "geopolitique", c)
        elif c.startswith("GPR_MENSUEL"):
            mettre(c, np.log(d[c].where(d[c] > 0)), "geopolitique", c)
        elif c.startswith("PRIX_"):
            f = "couts_production" if c in ("PRIX_UREE", "PRIX_DAP", "PRIX_TSP", "PRIX_POTASSE") else "demande_substituts"
            for n in (21, 63):
                mettre(f"{c}_d{n}", d[c].diff(n), f, c)
        elif c == "CFTC_INTERET_OUVERT":
            mettre(f"{c}_r20", np.log(d[c]).diff(20), "investisseurs_biais", c)
        elif c.startswith("CFTC_"):
            mettre(c, d[c], "investisseurs_biais", c)
            mettre(f"{c}_d20", d[c].diff(20), "investisseurs_biais", c)
        elif c.startswith("TRENDS_"):
            mettre(c, d[c], "investisseurs_biais", c)
        elif c.startswith("GDELT_cacao"):
            mettre(f"{c}_m20", d[c].rolling(20, min_periods=10).mean(), "investisseurs_biais", c)
    mettre("ONI", d["ONI"], "climat", "ONI")
    mettre("ONI_d63", d["ONI"].diff(63), "climat", "ONI")
    X = pd.DataFrame(X).replace([np.inf, -np.inf], np.nan)
    return X, pd.DataFrame(fiche, columns=["variable", "famille", "colonne_brute", "bloc"]).set_index("variable")


class Preparation:
    """Couverture, bornes, mediane, centrage-reduction et filtre de correlation."""

    def __init__(self, A: np.ndarray):
        present = np.isfinite(A).mean(axis=0) >= COUVERTURE
        cols = np.flatnonzero(present)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            q = np.nanpercentile(A[:, cols], [0.5, 50, 99.5], axis=0)
        B = self._remplir(A[:, cols], q)
        sd = B.std(axis=0)
        varie = sd > 1e-10
        cols, q, B, sd = cols[varie], q[:, varie], B[:, varie], sd[varie]
        Z = (B - B.mean(axis=0)) / sd
        C = np.abs(Z.T @ Z) / len(Z)
        garde = []
        for j in range(C.shape[0]):
            if not garde or C[j, garde].max() <= CORR_MAX:
                garde.append(j)
        self.n_avant_corr = len(cols)
        self.cols, self.q, self.sd, self.moy = cols[garde], q[:, garde], sd[garde], B.mean(axis=0)[garde]
        self.Z = Z[:, garde]

    @staticmethod
    def _remplir(A, q):
        return np.clip(np.where(np.isfinite(A), A, q[1]), q[0], q[2])

    def appliquer(self, A: np.ndarray) -> np.ndarray:
        return (self._remplir(A[:, self.cols], self.q) - self.moy) / self.sd


def ols(Z, y):
    M = np.column_stack([np.ones(len(Z)), Z])
    return np.linalg.lstsq(M, y, rcond=None)[0]


def grille(Z, y):
    haut = np.abs(Z.T @ (y - y.mean())).max() / len(y)
    return np.geomspace(haut, haut * EPS, N_LAMBDA)


def chemin(Z, y, lambdas):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        _, B, _ = lasso_path(Z, y - y.mean(), alphas=lambdas, precompute=Z.T @ Z, max_iter=3000, tol=1e-3)
    return B


class Pli:
    """Preparations d'un entrainement et de ses decoupes internes, reutilisables pour plusieurs cibles."""

    def __init__(self, A: np.ndarray, h: int):
        self.p = Preparation(A)
        self.internes = []
        for a, b in TimeSeriesSplit(N_INTERNES, gap=h).split(A):
            q = Preparation(A[a])
            self.internes.append((a, b, q, q.appliquer(A[b])))

    def choisir(self, y: np.ndarray):
        """Lambda par validation chronologique interne : courbe, minimum, et regle a un ecart-type."""
        lambdas = grille(self.p.Z, y)
        err = np.array([((y[b][:, None] - y[a].mean() - Zb @ chemin(q.Z, y[a], lambdas)) ** 2).mean(axis=0)
                        for a, b, q, Zb in self.internes])
        m, se = err.mean(axis=0), err.std(axis=0, ddof=1) / np.sqrt(len(err))
        i = int(m.argmin())
        return lambdas, m, se, i, int(np.flatnonzero(m <= m[i] + se[i])[0])

    def ajuster(self, y: np.ndarray, un_se: bool = False) -> dict:
        lambdas, m, se, i, j = self.choisir(y)
        k = j if un_se else i
        B = chemin(self.p.Z, y, lambdas)
        b = B[:, k]
        s = np.flatnonzero(np.abs(b) > 1e-10)
        return {"lambda": lambdas[k], "sel": s, "cols": self.p.cols[s], "lasso": b[s], "ols": ols(self.p.Z[:, s], y),
                "moyenne": y.mean(), "lambdas": lambdas, "cv": m, "cv_se": se, "i_min": i, "i_1se": j, "chemin": B}

    def prevoir(self, f: dict, A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        Z = self.p.appliquer(A)[:, f["sel"]]
        return f["moyenne"] + Z @ f["lasso"], f["ols"][0] + Z @ f["ols"][1:]


def recaler_constante(m: LogisticRegression, Z: np.ndarray, y: np.ndarray) -> LogisticRegression:
    """Liblinear penalise la constante : on la recalcule, a coefficients fixes, pour que la moyenne
    des probabilites soit la frequence observee (condition du maximum de vraisemblance sans penalite)."""
    s = Z @ m.coef_[0]
    c = brentq(lambda c: expit(s + c).mean() - y.mean(), -50, 50)
    m.intercept_ = np.array([c])
    return m


def logit_l1(pli: Pli, y: np.ndarray, n_c: int = 15) -> tuple[LogisticRegression, float]:
    cs = l1_min_c(pli.p.Z, y, loss="log") * np.geomspace(1, 100, n_c)

    def modele(c):
        return LogisticRegression(l1_ratio=1, solver="liblinear", C=c, intercept_scaling=10, max_iter=500,
                                  tol=1e-3, random_state=GRAINE)
    err = np.full((N_INTERNES, n_c), np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for i, (a, b, q, Zb) in enumerate(pli.internes):
            for j, c in enumerate(cs):
                # C multiplie une somme : on le ramene a la taille de la decoupe.
                g = recaler_constante(modele(c * len(y) / len(a)).fit(q.Z, y[a]), q.Z, y[a])
                err[i, j] = log_loss(y[b], g.predict_proba(Zb)[:, 1], labels=[0, 1])
        c = cs[int(err.mean(axis=0).argmin())]
        return recaler_constante(modele(c).fit(pli.p.Z, y), pli.p.Z, y), c


def newey_west(Z: np.ndarray, y: np.ndarray, retards: int) -> dict:
    """OLS avec constante et erreurs de Newey-West (noyau de Bartlett)."""
    M = np.column_stack([np.ones(len(Z)), Z])
    n, k = M.shape
    inv = np.linalg.inv(M.T @ M)
    b = inv @ M.T @ y
    e = y - M @ b
    U = M * e[:, None]
    S = U.T @ U
    for l in range(1, retards + 1):
        G = U[l:].T @ U[:-l]
        S += (1 - l / (retards + 1)) * (G + G.T)
    se = np.sqrt(np.diag(inv @ S @ inv) * n / (n - k))
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    vif = np.diag(np.linalg.inv(np.corrcoef(Z.T))) if Z.shape[1] > 1 else np.ones(Z.shape[1])
    dw = (np.diff(e) ** 2).sum() / (e @ e)
    return {"b": b, "se": se, "r2": r2, "r2_ajuste": 1 - (1 - r2) * (n - 1) / (n - k), "residus": e, "vif": vif,
            "n": n, "rmse": np.sqrt((e @ e) / n), "mae": np.abs(e).mean(), "durbin_watson": dw}


def p_student(t, ddl):
    return 2 * stats.t.sf(np.abs(t), ddl)


def benjamini_hochberg(p: np.ndarray) -> np.ndarray:
    """Valeurs p ajustees ; les valeurs manquantes restent manquantes."""
    p = np.asarray(p, float)
    res, ok = np.full(len(p), np.nan), np.flatnonzero(np.isfinite(p))
    if len(ok):
        o = ok[np.argsort(p[ok])]
        a = p[o] * len(o) / np.arange(1, len(o) + 1)
        res[o] = np.minimum(1, np.minimum.accumulate(a[::-1])[::-1])
    return res


def holm(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, float)
    o = np.argsort(p)
    res = np.empty(len(p))
    res[o] = np.minimum(1, np.maximum.accumulate(p[o] * (len(p) - np.arange(len(p)))))
    return res


def p_bootstrap(gain: np.ndarray, bloc: int, tirages: int = 2000) -> tuple[float, float, float]:
    """P unilaterale de « gain moyen <= 0 » et intervalle a 95 %, par blocs de seances consecutives."""
    g = np.asarray(gain, float)
    n, alea = len(g), np.random.default_rng(GRAINE)
    bloc = min(bloc, n // 2)
    dep = alea.integers(0, n - bloc + 1, (tirages, int(np.ceil(n / bloc))))
    c = np.concatenate([[0.0], np.cumsum(g)])
    moy = (c[dep + bloc] - c[dep]).sum(axis=1) / (dep.shape[1] * bloc)
    return float((1 + (moy <= 0).sum()) / (tirages + 1)), *np.percentile(moy, [2.5, 97.5])
