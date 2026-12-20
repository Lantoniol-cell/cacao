"""Moteur probabiliste HAR + formes de distribution, et benchmarks (protocole, section 2)."""
import numpy as np
from scipy import stats

from cacao.lasso import ols

TAUS = np.arange(1, 200) / 200
Z = stats.norm.ppf(TAUS)
FEATS = {"negociable": ["lpk1", "lpk5", "lpk20", "lrv60"], "public": ["lrv5", "lrv20", "lrv60"]}


def cible(serie, h):
    if h == 1:
        return "f_lpk1" if serie == "negociable" else "f_lrv5"
    return f"f_lrv{h}"


class HAR:
    """Regression de la log-volatilite future sur les log-volatilites passees ; residus standardises empiriques."""

    def __init__(self, X, tr, h, serie):
        self.h, self.f = h, FEATS[serie]
        A = X[self.f].to_numpy(float)
        yv = X[cible(serie, h)].to_numpy(float)
        g = tr[np.isfinite(A[tr]).all(1) & np.isfinite(yv[tr])]
        self.b = ols(A[g], yv[g])
        self.res_vol = yv[g] - self.prevoir_log(A[g])  # residus de la regression de volatilite (episodes)
        y = X[f"y{h}"].to_numpy(float)
        g2 = tr[np.isfinite(A[tr]).all(1) & np.isfinite(y[tr])]
        e = y[g2] / self.sigma(A[g2])
        self.e = np.sort(e - e.mean())
        self.qe = np.quantile(self.e, TAUS)
        self.sd = self.e.std()
        self.df, _, self.sc = stats.t.fit(self.e, floc=0)

    def prevoir_log(self, A):
        return self.b[0] + A @ self.b[1:]

    def sigma(self, A):
        return np.exp(self.prevoir_log(A)) * np.sqrt(self.h / 252)

    def quantiles(self, A, forme="fhs"):
        s = self.sigma(A)[:, None]
        if forme == "fhs":
            return s * self.qe
        if forme == "normale":
            return s * self.sd * Z
        return s * self.sc * stats.t.ppf(TAUS, self.df)


def q_historique(r, idx, h, fen=756):
    """Quantiles des sommes de h rendements journaliers sur les fen dernieres seances (connues en t)."""
    c = np.concatenate([[0.0], np.cumsum(np.nan_to_num(r))])
    Q = np.empty((len(idx), len(TAUS)))
    for i, t in enumerate(idx):
        fin = t + 1
        deb = max(h, fin - fen + h)
        s = c[deb:fin + 1] - c[deb - h:fin + 1 - h]
        Q[i] = np.quantile(s, TAUS)
    return Q


def ewma_sigma(r, lam=.94):
    v = np.empty(len(r))
    x = np.nan_to_num(r)
    v[0] = np.nanvar(r[:60])
    for t in range(1, len(r)):
        v[t] = lam * v[t - 1] + (1 - lam) * x[t] ** 2
    return np.sqrt(v)  # sigma journaliere pour t+1, connue en t


def garch_quantiles(r, tr, te, h):
    """GARCH(1,1)-t estime sur l'entrainement, filtre avec parametres fixes ; variance a h seances analytique."""
    from arch import arch_model
    x = 100 * np.nan_to_num(r)
    res = arch_model(x[tr], mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
    om, al, be, nu = (res.params[k] for k in ("omega", "alpha[1]", "beta[1]", "nu"))
    v = np.empty(len(x))
    v[0] = x[tr].var()
    for t in range(1, len(x)):
        v[t] = om + al * x[t - 1] ** 2 + be * v[t - 1]
    v1 = om + al * x ** 2 + be * v  # variance de t+1 connue en t
    pers = al + be
    lv = om / (1 - pers) if pers < 1 else v1
    var_h = sum(lv + pers ** (k - 1) * (v1 - lv) for k in range(1, h + 1))
    s = np.sqrt(var_h[te]) / 100
    if h == 1:
        return s[:, None] * stats.t.ppf(TAUS, nu) * np.sqrt((nu - 2) / nu)
    return s[:, None] * Z


def crps(Q, y):
    """CRPS approche : 2 x moyenne des pertes de quantile sur la grille TAUS."""
    d = y[:, None] - Q
    return 2 * np.mean(np.maximum(TAUS * d, (TAUS - 1) * d), axis=1)


def pit(Q, y):
    return ((Q < y[:, None]).sum(1) + .5) / (len(TAUS) + 1)


def couverture(Q, y, niveau):
    a = (1 - niveau) / 2
    lo, hi = int(round(a * 200)) - 1, int(round((1 - a) * 200)) - 1
    return (y >= Q[:, lo]) & (y <= Q[:, hi])
