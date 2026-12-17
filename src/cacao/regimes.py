"""Regimes de Markov et ruptures de moyenne (protocole, point 23).

Le filtre en t n'utilise que les rendements jusqu'a t. Le lissage utilise tout l'echantillon : il
ne sert qu'a mesurer, apres coup, ce que le temps reel a manque.
"""
import math

import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln


def densites(e: np.ndarray, sig: np.ndarray, nu: float) -> np.ndarray:
    """Student de variance sig^2. e : (n, K) ou (n, 1)."""
    s2 = sig ** 2 * (nu - 2)
    c = gammaln((nu + 1) / 2) - gammaln(nu / 2) - .5 * np.log(np.pi * s2)
    return np.exp(c - (nu + 1) / 2 * np.log1p(e ** 2 / s2))


def stationnaire(P: np.ndarray) -> np.ndarray:
    k = len(P)
    A = np.vstack([P.T - np.eye(k), np.ones(k)])
    return np.clip(np.linalg.lstsq(A, np.r_[np.zeros(k), 1.0], rcond=None)[0], 1e-12, 1)


def filtrer(D: np.ndarray, P: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Probabilites filtrees (n, K) et log-densite predictive de chaque seance."""
    k = len(P)
    p = stationnaire(P).tolist()
    Pl, lignes, ll = P.tolist(), [], []
    rk = range(k)
    for d in D.tolist():
        j = [p[i] * d[i] for i in rk]
        s = sum(j) or 1e-300
        f = [x / s for x in j]
        lignes.append(f)
        ll.append(math.log(s))
        p = [sum(f[i] * Pl[i][m] for i in rk) for m in rk]
    return np.array(lignes), np.array(ll)


def lisser(F: np.ndarray, P: np.ndarray) -> np.ndarray:
    """Lissage de Kim : utilise le futur."""
    S = F.copy()
    for t in range(len(F) - 2, -1, -1):
        pred = F[t] @ P
        S[t] = F[t] * (P @ (S[t + 1] / np.maximum(pred, 1e-300)))
    return S


class Markov:
    """K regimes de volatilite. `ar` : constante par regime et coefficient autoregressif commun."""

    def __init__(self, K: int = 2, ar: bool = False):
        self.K, self.ar = K, ar

    def _lire(self, x):
        K = self.K
        nc = K if self.ar else 1
        c, phi = x[:nc], (math.tanh(x[nc]) if self.ar else 0.0)
        i = nc + self.ar
        sig, nu = np.exp(x[i:i + K]), 2.05 + math.exp(min(x[i + K], 6))
        z = x[i + K + 1:].reshape(K, K - 1)
        P = np.empty((K, K))
        for a in range(K):
            autres = [b for b in range(K) if b != a]
            w = np.exp(np.clip(z[a], -30, 30))
            P[a, a] = 1 / (1 + w.sum())
            P[a, autres] = w * P[a, a]
        return c, phi, sig, nu, P

    def _residus(self, r, c, phi):
        avant = np.r_[c.mean(), r[:-1]]
        return (r - phi * avant)[:, None] - c[None, :]

    def _ll(self, x, r):
        c, phi, sig, nu, P = self._lire(x)
        v = filtrer(densites(self._residus(r, c, phi), sig, nu) * np.ones(self.K), P)[1].sum()
        return -v / len(r) if np.isfinite(v) else 1e6

    def ajuster(self, r: np.ndarray) -> "Markov":
        """r en %, sans valeur manquante. Departs fixes : ecarts entre regimes et persistances."""
        K, s, m = self.K, r.std(), np.median(r)
        meilleurs = []
        for ecart in (.35, .7):
            for reste in (.95, .99):
                z = np.full(K * (K - 1), math.log((1 - reste) / reste / (K - 1)))
                x0 = np.r_[np.full(K if self.ar else 1, m), [0.0] * self.ar, math.log(s) + np.linspace(-ecart, ecart, K), math.log(4.0), z]
                meilleurs.append(minimize(self._ll, x0, args=(r,), method="L-BFGS-B", options={"maxiter": 300},
                                          bounds=[(None, None)] * (len(x0) - len(z)) + [(-12, 3)] * len(z)))
        o = min(meilleurs, key=lambda q: q.fun)
        c, phi, sig, nu, P = self._lire(o.x)
        i = np.argsort(sig)
        self.c, self.phi, self.sig, self.nu, self.P = (c[i] if self.ar else c), phi, sig[i], nu, P[np.ix_(i, i)]
        self.llf, self.k = -o.fun * len(r), len(o.x)
        self.accord = sum(q.fun < o.fun + 1e-4 for q in meilleurs)  # departs qui atteignent l'optimum
        return self

    def filtre(self, r: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return filtrer(densites(self._residus(r, self.c, self.phi), self.sig, self.nu) * np.ones(self.K), self.P)

    def _probas(self, F, h):
        Q, sortie = F, []
        for _ in range(h):
            Q = Q @ self.P
            sortie.append(Q)
        return sortie

    def log_volatilite(self, F: np.ndarray, h: int) -> np.ndarray:
        """Log-volatilite annualisee sur h seances, par l'esperance du log de la variance."""
        var = np.mean([np.exp(Q @ np.log(self.sig ** 2)) for Q in self._probas(F, h)], axis=0)
        return np.log(np.sqrt(var * 252) / 100)

    def rendement(self, r: np.ndarray, F: np.ndarray, h: int) -> np.ndarray:
        """Somme des rendements attendus de t+1 a t+h, meme unite que r."""
        e, total = r, 0.0
        for Q in self._probas(F, h):
            e = Q @ (self.c if self.ar else np.repeat(self.c, self.K)) + self.phi * e
            total = total + e
        return total


def ruptures(y: np.ndarray, mini: int = 24, maxi: int = 5) -> dict:
    """Ruptures de moyenne optimales pour 0 a `maxi` ruptures ; nombre choisi par LWZ et par BIC.

    Une rupture est l'indice de la premiere observation du nouveau segment.
    """
    n = len(y)
    c, c2 = np.r_[0, np.cumsum(y)], np.r_[0, np.cumsum(y ** 2)]

    def sse(i, j):
        return c2[j] - c2[i] - (c[j] - c[i]) ** 2 / (j - i)
    maxi = min(maxi, n // mini - 1)
    cout = [[sse(0, j) if j >= mini else np.inf for j in range(n + 1)]]
    passe = []
    for m in range(1, maxi + 1):
        L, B = [np.inf] * (n + 1), [0] * (n + 1)
        for j in range((m + 1) * mini, n + 1):
            L[j], B[j] = min((cout[-1][i] + sse(i, j), i) for i in range(m * mini, j - mini + 1))
        cout.append(L)
        passe.append(B)
    res = {"dates": [[]], "sse": [cout[0][n]]}
    for m in range(1, maxi + 1):
        j, d = n, []
        for B in reversed(passe[:m]):
            j = B[j]
            d.append(j)
        res["dates"].append(d[::-1])
        res["sse"].append(cout[m][n])
    q = np.array([2 * m + 1 for m in range(maxi + 1)])  # m+1 moyennes et m dates
    s = np.array(res["sse"])
    res["bic"] = int(np.argmin(np.log(s / n) + q * np.log(n) / n))
    res["lwz"] = int(np.argmin(np.log(s / (n - q)) + q * .299 * np.log(n) ** 2.1 / n))
    return res
