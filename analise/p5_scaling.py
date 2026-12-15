#!/usr/bin/env python3
"""Parte 5 — lei de escala janela x perda (5.1 e 5.2).

Para cada rodada em dados/p5/<cc>-p*/rep*: janela media (sem os 20 s iniciais), reducoes e
timeouts (detect_backoffs), vazao, carga da CPU. Ajusta log w = a + b log p com todas as
rodadas de cada algoritmo e estima alfa = -1/b com IC 95%.
Gera figuras/p5-scaling.png, resultados/p5_rodadas.csv e resultados/p5_resumo.json.

Uso: python3 analise/p5_scaling.py
"""
import glob
import json
import os

import numpy as np
import pandas as pd

from comum import DADOS, FIG, RES, estilo, media_ic, t975
import ig_metrics as igm

DESCARTE = 20.0
RTTS_SIMULA = 2e5
plt = estilo()


def analisa(run):
    md = json.load(open(os.path.join(run, "metadata.json")))
    a = md["args"]
    df = pd.read_csv(glob.glob(os.path.join(run, "flow*.csv"))[0])
    reg = df[df.t_s >= DESCARTE]
    red, to = igm.detect_backoffs(df.t_s, df.cwnd_pkts, df.ssthresh_pkts)
    dur = reg.t_s.iloc[-1] - reg.t_s.iloc[0]
    rtt = reg.srtt_ms.mean() / 1e3
    return dict(rodada=os.path.relpath(run, DADOS), cc=a["cc"], p=a["loss"] / 100, w=reg.cwnd_pkts.mean(),
                reducoes=int(np.sum(red >= DESCARTE)), timeouts=int(np.sum(to >= DESCARTE)), duracao_s=dur,
                srtt_ms=rtt * 1e3, rtts=dur / rtt, vazao_mbps=igm.throughput_mbps(df, DESCARTE),
                loadavg=md["loadavg_fim"][0], mathis=1.22 / np.sqrt(a["loss"] / 100))


def ajuste(x, y):
    n = len(x)
    b, a = np.polyfit(x, y, 1)
    res = y - (a + b * x)
    sxx = ((x - x.mean()) ** 2).sum()
    se_b = np.sqrt((res @ res) / (n - 2) / sxx)
    se_a = np.sqrt((res @ res) / (n - 2) * (1 / n + x.mean() ** 2 / sxx))
    r2 = 1 - (res @ res) / ((y - y.mean()) @ (y - y.mean()))
    return a, b, se_a, se_b, r2, n


def main():
    runs = sorted(r for r in glob.glob(os.path.join(DADOS, "p5", "*", "rep*"))
                  if os.path.exists(os.path.join(r, "metadata.json")))
    df = pd.DataFrame([analisa(r) for r in runs])
    df.to_csv(os.path.join(RES, "p5_rodadas.csv"), index=False, float_format="%.5g")
    resumo = {}
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    cores = {"reno": "#1f77b4", "cubic": "#d62728", "scalable": "#2ca02c"}
    for cc, g in df.groupby("cc"):
        a, b, se_a, se_b, r2, n = ajuste(np.log(g.p.values), np.log(g.w.values))
        t = t975(n - 2)
        alfa, h_alfa = -1 / b, t * se_b / b ** 2
        pts = g.groupby("p").agg(w=("w", "mean"), sd=("w", "std"), k=("w", "size"), red=("reducoes", "mean"),
                                 red_min=("reducoes", "min"), red_max=("reducoes", "max"), to=("timeouts", "mean"),
                                 rtts=("rtts", "mean"), srtt=("srtt_ms", "mean"))
        pts["ic"] = [t975(k - 1) * s / np.sqrt(k) for s, k in zip(pts.sd, pts.k)]
        pts["cv"] = pts.sd / pts.w
        pts["mathis"] = 1.22 / np.sqrt(pts.index)
        pts["horas_2e5_rtts"] = RTTS_SIMULA * pts.srtt / 1e3 / 3600
        resumo[cc] = dict(b=b, ic_b=t * se_b, alfa=alfa, ic_alfa=h_alfa, const=float(np.exp(a)),
                          ic_const=[float(np.exp(a - t * se_a)), float(np.exp(a + t * se_a))], r2=r2, n_rodadas=n,
                          pontos=pts.reset_index().to_dict(orient="records"))
        ax.errorbar(pts.index, pts.w, yerr=pts.ic, fmt="o", ms=6, capsize=4, color=cores.get(cc, "k"),
                    label=f"{cc}: média de {int(pts.k.iloc[0])} rodadas, IC 95%")
        pp = np.logspace(np.log10(df.p.min() / 1.6), np.log10(df.p.max() * 1.6), 50)
        ax.plot(pp, np.exp(a) * pp ** b, color=cores.get(cc, "k"), lw=1,
                label=f"ajuste: inclinação {b:.3f} ± {t * se_b:.3f} → α̂ = {alfa:.2f} ± {h_alfa:.2f}")
    pp = np.logspace(np.log10(df.p.min() / 1.6), np.log10(df.p.max() * 1.6), 50)
    ax.plot(pp, 1.22 / np.sqrt(pp), "k--", lw=1, label="Mathis: 1,22/√p (α = 2)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("probabilidade de perda p")
    ax.set_ylabel("janela média $\\bar w$ (pacotes)")
    ax.set_title("Parte 5.1 — janela × perda (RTT 100 ms, 50 Mb/s, 200 s por rodada)", fontsize=10)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "p5-scaling.png"))
    plt.close(fig)
    with open(os.path.join(RES, "p5_resumo.json"), "w") as fh:
        json.dump(resumo, fh, indent=2, default=float)

    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(df.round(3).to_string(index=False))
    for cc, r in resumo.items():
        print(f"\n[{cc}] inclinacao {r['b']:.3f} +- {r['ic_b']:.3f} | alfa {r['alfa']:.2f} +- {r['ic_alfa']:.2f} | "
              f"constante {r['const']:.2f} [{r['ic_const'][0]:.2f}, {r['ic_const'][1]:.2f}] | R2 {r['r2']:.4f}")
        print(pd.DataFrame(r["pontos"]).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
