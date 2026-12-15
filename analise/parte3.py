#!/usr/bin/env python3
"""Parte 3 — aquecimento: confere 3.1 e 3.2 com o ig_metrics.py (e o bonus B3).

Uso: python3 analise/parte3.py     (grava resultados/parte3.txt)
"""
import os

import numpy as np

from comum import RES
import ig_metrics as igm

linhas = []


def p(s=""):
    print(s)
    linhas.append(s)


mu, c = np.ones(2), 10.0
xs = igm.optimum(mu, c)
p("3.1  c = 10, n = 2, x* = %s" % xs)
p(f"{'x':>8} {'AM':>5} {'GM':>5} {'U':>9} {'rho':>5} {'I':>9} {'U+I':>9} {'D_IS(x||x*)':>12}")
for x in [(8, 2), (4, 1)]:
    x = np.array(x, float)
    U, I, D = igm.unfairness(x, mu), igm.inefficiency(x, mu, c), igm.itakura_saito(x, xs)
    p(f"{str(tuple(int(v) for v in x)):>8} {x.mean():5.2f} {np.sqrt(x.prod()):5.2f} {U:9.6f} "
      f"{igm.projected_utilization(x, mu, c):5.2f} {I:9.6f} {U + I:9.6f} {D:12.6f}")
p("A mao: U(8,2) = 2 ln(5/4) = %.6f;  I(4,1) = 2(0,5 - ln 0,5 - 1) = %.6f" % (2 * np.log(1.25), 2 * (0.5 - np.log(0.5) - 1)))

rng = np.random.default_rng(2026)
erro = 0.0
for _ in range(1000):
    x = rng.uniform(0.1, 100, size=rng.integers(2, 6))
    lam = rng.uniform(0.01, 100)
    erro = max(erro, abs(igm.unfairness(lam * x, np.ones(x.size)) - igm.unfairness(x, np.ones(x.size))))
p(f"Invariancia: max |U(lambda x) - U(x)| em 1000 sorteios (n de 2 a 5, lambda de 0,01 a 100) = {erro:.1e}")
p("Prova: U(lambda x) = n log(lambda AM / lambda GM) = n log(AM/GM) = U(x). Uma perda que atinge todos")
p("os fluxos e x -> beta x: logo nao muda U (so I).")
p()
p("3.2  x = (1+u, 1-u):  AM = 1, GM = sqrt(1-u^2),  U = -ln(1-u^2) = u^2 + u^4/2 + ...")
p(f"{'u':>6} {'U (ig_metrics)':>15} {'-ln(1-u^2)':>12} {'u^2':>8} {'U/u^2':>8}")
for u in (0.2, 0.1, 0.05):
    x = np.array([1 + u, 1 - u])
    U = igm.unfairness(x, mu)
    p(f"{u:6.2f} {U:15.8f} {-np.log(1 - u * u):12.8f} {u * u:8.4f} {U / u ** 2:8.4f}")
p("Se u encolhe por beta, U ~ u^2 encolhe por beta^2: no Reno, 0,5^2 = 0,25 por ciclo.")
p()
p("B3  amplitude de I no regime, n(beta - ln beta - 1):")
for nome, b in [("Reno", 0.5), ("CUBIC", 0.7)]:
    a = b - np.log(b) - 1
    p(f"   {nome:6s} beta = {b}:  n = 2 -> {2 * a:.4f}   n = 3 -> {3 * a:.4f}")

with open(os.path.join(RES, "parte3.txt"), "w") as fh:
    fh.write("\n".join(linhas) + "\n")
