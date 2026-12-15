#!/usr/bin/env python3
"""Bonus B4 — testa as metricas do ig_metrics.py contra as formulas do Apendice A.

Uso: python3 analise/test_ig_metrics.py      (ou: python3 -m pytest analise/test_ig_metrics.py)
"""
import numpy as np

from comum import RAIZ  # noqa: F401  (coloca ig_starter no caminho)
import ig_metrics as igm


def _pontos(mu, k=1000, seed=0):
    rng = np.random.default_rng(seed)
    n = len(mu)
    for _ in range(k):
        yield rng.uniform(0.01, 50, size=n), rng.uniform(1, 200)


def _identidade(mu):
    mu = np.asarray(mu, float)
    pior = 0.0
    for x, c in _pontos(mu):
        D = igm.itakura_saito(x, igm.optimum(mu, c))
        pior = max(pior, abs(D - igm.unfairness(x, mu) - igm.inefficiency(x, mu, c)))
    return pior


def test_identidade_mu_1():
    assert _identidade([1, 1, 1]) < 1e-10


def test_identidade_mu_pesos():
    assert _identidade([1, 1 / 4, 1 / 9]) < 1e-10


def test_invariancia_escala():
    rng = np.random.default_rng(1)
    for x, _ in _pontos([1, 1 / 4, 1 / 9]):
        lam = rng.uniform(0.01, 100)
        assert abs(igm.unfairness(lam * x, [1, 1 / 4, 1 / 9]) - igm.unfairness(x, [1, 1 / 4, 1 / 9])) < 1e-10


def test_formulas_apendice():
    x, mu, c = np.array([3.0, 5.0, 2.0]), np.array([1, 1 / 4, 1 / 9]), 12.0
    z = x / mu
    am, gm = z.mean(), np.exp(np.log(z).mean())
    rho = am * mu.sum() / c
    assert np.isclose(igm.unfairness(x, mu), 3 * np.log(am / gm))
    assert np.isclose(igm.inefficiency(x, mu, c), 3 * (rho - np.log(rho) - 1))


def test_detect_backoffs_dente_de_serra():
    t = np.arange(0, 30, 0.01)
    w = np.empty_like(t)
    v = 10.0
    for i in range(t.size):          # +1 a cada 0,1 s, cai pela metade (em 5 amostras) ao passar de 20
        v = v + 0.1 if v < 20 else 10.0
        w[i] = np.floor(v)
    red, to = igm.detect_backoffs(t, w, np.full_like(t, 10.0))
    assert len(to) == 0 and 25 <= len(red) <= 31


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("test_"):
            f()
            print("ok ", nome)
    print(f"erro maximo da identidade: mu = 1 -> {_identidade([1, 1, 1]):.1e}; "
          f"mu = (1, 1/4, 1/9) -> {_identidade([1, 1 / 4, 1 / 9]):.1e}")
