#!/usr/bin/env python3
"""Checagem da Parte 5 + primeira estimativa de alfa (rascunho da 5.1).

Para cada rodada em dados/p5: janela media (descartando os 20 s iniciais), previsao de
Mathis, mudancas de ssthresh, timeouts, vazao e carga da CPU. Depois ajusta
log(w) = a + b log(p) com todas as rodadas e da alfa = -1/b com IC 95%.

Uso: python3 analise/sanidade_p5.py          (nao precisa de sudo)
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESCARTE_S = 20.0
T_975 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23,
         11: 2.20, 12: 2.18, 13: 2.16, 14: 2.14, 15: 2.13, 16: 2.12, 18: 2.10, 20: 2.09, 25: 2.06, 30: 2.04}


def t975(df):
    return T_975.get(df, 1.96 if df > 30 else T_975[min(T_975, key=lambda k: abs(k - df))])


def checar(run, ncpu):
    md = json.load(open(os.path.join(run, "metadata.json")))
    a = md["args"]
    p = a["loss"] / 100.0
    d = pd.read_csv(glob.glob(os.path.join(run, "flow*.csv"))[0])
    reg = d[d.t_s >= DESCARTE_S]
    w = reg.cwnd_pkts.mean()
    ss = d.ssthresh_pkts.dropna()
    mud = int((ss.diff().fillna(0) != 0).sum())
    to = int(((d.cwnd_pkts <= 2) & (d.cwnd_pkts.shift(1) > 2)).sum())
    b = reg.dropna(subset=["bytes_acked"])
    vaz = 8e-6 * (b.bytes_acked.iloc[-1] - b.bytes_acked.iloc[0]) / (b.t_s.iloc[-1] - b.t_s.iloc[0])
    la = md["loadavg_fim"][0]
    avisos = []
    if la > 0.8 * ncpu:
        avisos.append(f"CPU perto de saturar ({la:.2f})")
    if vaz > 0.9 * a["bw"]:
        avisos.append("vazao perto de C: capacidade pode estar limitando")
    if d.t_s.max() < 0.9 * a["duration"]:
        avisos.append("rodada curta")
    return dict(rodada=os.path.relpath(run, os.path.join(RAIZ, "dados")), p=p, w_media=round(w, 2),
                mathis=round(1.22 / np.sqrt(p), 1), razao=round(w / (1.22 / np.sqrt(p)), 2),
                mud_ssthresh=mud, timeouts=to, vazao_Mbps=round(vaz, 2), loadavg=round(la, 2),
                ok="ok" if not avisos else "!! " + "; ".join(avisos))


def main():
    runs = sorted(r for r in glob.glob(os.path.join(RAIZ, "dados", "p5", "*", "rep*"))
                  if os.path.exists(os.path.join(r, "metadata.json")))
    if not runs:
        sys.exit("nenhuma rodada em dados/p5")
    df = pd.DataFrame([checar(r, os.cpu_count()) for r in runs])
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 60):
        print(df.to_string(index=False))

    print("\nJanela media por p (media +- desvio entre repeticoes):")
    g = df.groupby("p").w_media.agg(["mean", "std", "count"])
    g["mathis"] = 1.22 / np.sqrt(g.index)
    print(g.round(2).to_string())

    for cc_pref in sorted({r.split("/")[1].split("-")[0] for r in df.rodada}):
        sub = df[df.rodada.str.contains(f"/{cc_pref}-")]
        x, y = np.log(sub.p.values), np.log(sub.w_media.values)
        n = len(x)
        if n < 3 or len(set(x)) < 2:
            continue
        b, a = np.polyfit(x, y, 1)
        res = y - (a + b * x)
        se_b = np.sqrt(res @ res / (n - 2) / ((x - x.mean()) @ (x - x.mean())))
        alfa = -1 / b
        se_alfa = se_b / b ** 2
        t = t975(n - 2)
        r2 = 1 - (res @ res) / ((y - y.mean()) @ (y - y.mean()))
        print(f"\n[{cc_pref}] ajuste log w = a + b log p com {n} rodadas: "
              f"b = {b:.3f} +- {t * se_b:.3f} (IC 95%), R2 = {r2:.4f}")
        print(f"[{cc_pref}] alfa = -1/b = {alfa:.2f} +- {t * se_alfa:.2f}  (teoria Reno: 2; inclinacao -0,5)")
        print(f"[{cc_pref}] constante: exp(a) = {np.exp(a):.2f}  (Mathis: 1,22)")


if __name__ == "__main__":
    main()
