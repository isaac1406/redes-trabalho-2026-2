#!/usr/bin/env python3
"""Checagem de sanidade das rodadas (Partes 2 e 4) — rodar ANTES de analisar.

Para cada rodada em dados/p2 e dados/p4 imprime: fila maxima x buffer, RTT do ping
(media, desvio, min, max) x faixa teorica, vazao total x capacidade, reducoes de janela
e carga da CPU. Marca com '!!' o que sair do esperado (Secao "Erros comuns" do enunciado).

Uso: python3 analise/sanidade.py          (nao precisa de sudo)
"""
import glob
import json
import os
import re
import sys

import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PING_RE = re.compile(r"^\[(\d+\.\d+)\].*time=([\d.]+) ms")
MS_POR_PACOTE = 1500 * 8 / 1.5e6 * 1e3      # 8 ms por pacote na fila a 1,5 Mb/s


def ping_rtts(path):
    with open(path) as fh:
        return pd.Series([float(m.group(2)) for l in fh if (m := PING_RE.match(l))])


def vazao_total(run, t_ini):
    """Soma das vazoes dos fluxos (Mb/s) a partir de t_ini, via bytes_acked."""
    tot = 0.0
    for f in sorted(glob.glob(os.path.join(run, "flow*.csv"))):
        d = pd.read_csv(f).dropna(subset=["bytes_acked"])
        d = d[d.t_s >= t_ini]
        if len(d) > 1:
            tot += 8e-6 * (d.bytes_acked.iloc[-1] - d.bytes_acked.iloc[0]) / (d.t_s.iloc[-1] - d.t_s.iloc[0])
    return tot


def reducoes(run):
    out = []
    for f in sorted(glob.glob(os.path.join(run, "flow*.csv"))):
        s = pd.read_csv(f).ssthresh_pkts.dropna()
        out.append(int((s.diff().fillna(0) != 0).sum()))
    return out


def checar(run, ncpu):
    md = json.load(open(os.path.join(run, "metadata.json")))
    a = md["args"]
    B, C = a["buffer"], a["bw"]
    avisos = []
    linha = {"rodada": os.path.relpath(run, os.path.join(RAIZ, "dados"))}

    q = pd.read_csv(os.path.join(run, "queue.csv")) if os.path.exists(os.path.join(run, "queue.csv")) else None
    if q is not None:
        linha["fila_max"] = int(q.backlog_pkts.max())
        linha["B"] = B
        if q.backlog_pkts.max() > B + 1 or q.backlog_pkts.max() < 0.7 * B:
            avisos.append(f"fila max {q.backlog_pkts.max()} longe de B={B}")

    if os.path.exists(os.path.join(run, "ping.txt")):
        r = ping_rtts(os.path.join(run, "ping.txt"))
        teto = a["rtt_ms"] if isinstance(a["rtt_ms"], (int, float)) else float(str(a["rtt_ms"]).split(",")[0])
        teto = float(teto) + MS_POR_PACOTE * B
        linha.update(rtt_med=round(r.mean(), 1), rtt_dp=round(r.std(), 1),
                     rtt_min=round(r.min(), 1), rtt_max=round(r.max(), 1), rtt_teto=round(teto))
        if r.max() > 1.1 * teto or r.min() < 0.9 * float(str(a["rtt_ms"]).split(",")[0]):
            avisos.append("RTT fora da faixa [RTTprop, RTTprop + 8q]")

    t_ini = a["stagger"] * (a["n"] - 1) + 20          # descarta o slow start inicial
    v = vazao_total(run, t_ini)
    linha.update(vazao=round(v, 2), C=C)
    if v > 1.03 * C or v < 0.85 * C:
        avisos.append(f"vazao {v:.2f} Mb/s fora de [0,85C, C]")

    linha["reducoes"] = "/".join(map(str, reducoes(run)))
    la = md["loadavg_fim"][0]
    linha["loadavg"] = round(la, 2)
    if la > 0.8 * ncpu:
        avisos.append(f"CPU perto de saturar (loadavg {la:.2f})")
    linha["ok"] = "ok" if not avisos else "!! " + "; ".join(avisos)
    return linha


def main():
    ncpu = os.cpu_count()
    runs = sorted(glob.glob(os.path.join(RAIZ, "dados", "p[24]", "*", "rep*")))
    runs = [r for r in runs if os.path.exists(os.path.join(r, "metadata.json"))]
    if not runs:
        sys.exit("nenhuma rodada em dados/p2 ou dados/p4")
    linhas = [checar(r, ncpu) for r in runs]
    df = pd.DataFrame(linhas).fillna("")
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 70):
        print(df.to_string(index=False))

    p2 = df[df.rodada.str.startswith("p2")]
    if len(p2):
        print("\nParte 2.2 — RTT do ping por buffer (media entre repeticoes):")
        p2 = p2.assign(q=p2.rodada.str.extract(r"q(\d+)")[0].astype(int))
        print(p2.groupby("q")[["rtt_med", "rtt_dp"]].agg(["mean", "std"]).round(1).to_string())


if __name__ == "__main__":
    main()
