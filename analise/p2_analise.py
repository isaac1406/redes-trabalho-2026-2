#!/usr/bin/env python3
"""Parte 2 — bufferbloat: tabela de RTT (2.2), relacao RTT x fila, pico/vale da cwnd (2.3).

Le dados/p2/q*/rep* e gera:
  resultados/p2_rodadas.csv     uma linha por rodada
  resultados/p2_resumo.json     medias e IC 95% por buffer
  figuras/p2-rtt-fila.png       RTT do ping contra a ocupacao da fila no mesmo instante

Uso: python3 analise/p2_analise.py
"""
import glob
import json
import os
import re

import numpy as np
import pandas as pd

from comum import DADOS, FIG, RES, estilo, media_ic
import ig_metrics as igm

PING_RE = re.compile(r"^\[(\d+\.\d+)\].*time=([\d.]+) ms")
plt = estilo()


def ping(path, t0):
    rows = []
    with open(path) as fh:
        for line in fh:
            m = PING_RE.match(line)
            if m:
                rows.append((float(m.group(1)) - t0, float(m.group(2))))
    return pd.DataFrame(rows, columns=["t_s", "rtt_ms"])


def analisa(run):
    md = json.load(open(os.path.join(run, "metadata.json")))
    a = md["args"]
    q, C, rtt0 = a["buffer"], a["bw"], float(a["rtt_ms"])
    ms_pkt = 1500 * 8 / (C * 1e6) * 1e3
    bdp = C * 1e6 * rtt0 / 1e3 / (1500 * 8)
    p = ping(os.path.join(run, "ping.txt"), md["inicio_epoch"])
    fila = pd.read_csv(os.path.join(run, "queue.csv"))
    fl = pd.read_csv(os.path.join(run, "flow1.csv"))
    # ocupacao da fila no instante em que o ping chegou ao gargalo: o ping -D marca a hora da
    # RESPOSTA; o envio foi rtt antes, e o netem de h1 atrasa 20 ms antes de s1
    t_fila = p.t_s.to_numpy() - p.rtt_ms.to_numpy() / 1e3 + rtt0 / 1e3
    idx = np.clip(np.searchsorted(fila.t_s.to_numpy(), t_fila) - 1, 0, len(fila) - 1)
    p["fila"] = fila.backlog_pkts.to_numpy()[idx]
    p["atraso_fila_ms"] = fila.backlog_bytes.to_numpy()[idx] * 8 / (C * 1e6) * 1e3   # ocupacao / taxa
    dur = p[(p.t_s > 5) & (p.t_s < a["duration"] - 2)]
    b, a0 = np.polyfit(dur.fila, dur.rtt_ms, 1)
    bb, ab = np.polyfit(dur.atraso_fila_ms, dur.rtt_ms, 1)
    bytes_pkt = float((fila.backlog_bytes / fila.backlog_pkts.where(fila.backlog_pkts > 0)).mean())
    # picos e vales da cwnd (sem o slow start)
    red, to = igm.detect_backoffs(fl.t_s, fl.cwnd_pkts, fl.ssthresh_pkts)
    t, c = fl.t_s.to_numpy(), fl.cwnd_pkts.to_numpy(float)
    picos, vales = [], []
    for tb in red[1:]:
        k = int(np.searchsorted(t, tb))
        j = k
        while j + 1 < len(c) and c[j + 1] <= c[j]:
            j += 1
        picos.append(c[k])
        vales.append(c[j])
    picos, vales = np.array(picos), np.array(vales)
    teto = rtt0 + ms_pkt * q
    return dict(rodada=os.path.relpath(run, DADOS), q=q, rtt_medio=p.rtt_ms.mean(), rtt_dp=p.rtt_ms.std(),
                rtt_min=p.rtt_ms.min(), rtt_max=p.rtt_ms.max(), rtt_medio_durante=dur.rtt_ms.mean(),
                frac_acima_teto=float((p.rtt_ms > teto).mean()), n_ping=len(p), teto=teto,
                fila_media=dur.fila.mean(), fila_max=int(fila.backlog_pkts.max()), fila_min_regime=int(
                    fila[(fila.t_s > 10) & (fila.t_s < a["duration"] - 2)].backlog_pkts.min()),
                ajuste_a_ms=a0, ajuste_b_ms_por_pkt=b, ajuste_bytes_a=ab, ajuste_bytes_b=bb, bytes_por_pkt=bytes_pkt,
                rtt_previsto_bytes=rtt0 + dur.atraso_fila_ms.mean(), ms_por_pkt_teorico=ms_pkt, rtt_previsto=rtt0 + ms_pkt * dur.fila.mean(),
                reducoes=len(red), timeouts=len(to), periodo_s=float(np.median(np.diff(red[1:]))) if len(red) > 2 else np.nan,
                pico_medio=picos.mean(), pico_dp=picos.std(), vale_medio=vales.mean(), vale_dp=vales.std(),
                razao_vale_pico=float(np.mean(vales / picos)), bdp=bdp, bdp_mais_q=bdp + q,
                vazao_mbps=igm.throughput_mbps(fl, 20), loadavg=md["loadavg_fim"][0], quedas_gargalo=int(
                    re.search(r"dropped (\d+)", md["qdisc_gargalo"]).group(1)), _ping=dur)


def main():
    runs = sorted(r for r in glob.glob(os.path.join(DADOS, "p2", "q*", "rep*"))
                  if os.path.exists(os.path.join(r, "metadata.json")))
    R = [analisa(r) for r in runs]
    df = pd.DataFrame([{k: v for k, v in r.items() if not k.startswith("_")} for r in R])
    df.to_csv(os.path.join(RES, "p2_rodadas.csv"), index=False, float_format="%.4g")
    resumo = {}
    for q, g in df.groupby("q"):
        resumo[int(q)] = {k: media_ic(g[k]) for k in ["rtt_medio", "rtt_dp", "pico_medio", "vale_medio",
                                                      "razao_vale_pico", "vazao_mbps", "fila_media",
                                                      "ajuste_b_ms_por_pkt", "ajuste_a_ms", "periodo_s",
                                                      "ajuste_bytes_a", "ajuste_bytes_b", "bytes_por_pkt",
                                                      "rtt_medio_durante", "rtt_previsto_bytes", "fila_min_regime",
                                                      "quedas_gargalo", "reducoes"]}
        resumo[int(q)].update(bdp_mais_q=float(g.bdp_mais_q.iloc[0]), teto=float(g.teto.iloc[0]),
                              frac_acima_teto=float(g.frac_acima_teto.mean()), repeticoes=int(len(g)))
    with open(os.path.join(RES, "p2_resumo.json"), "w") as fh:
        json.dump(resumo, fh, indent=2)

    fig, axs = plt.subplots(1, 2, figsize=(10, 4))
    for ax, q in zip(axs, sorted(df.q.unique())):
        pts = pd.concat([r["_ping"] for r in R if r["q"] == q])
        ax.plot(pts.atraso_fila_ms, pts.rtt_ms, ".", ms=1.5, alpha=0.25, color="#1f77b4", label="pings (3 repetições)")
        xx = np.linspace(0, pts.atraso_fila_ms.max(), 50)
        ax.plot(xx, 20 + xx, "k--", lw=1, label="RTT = 20 ms + ocupação / taxa")
        bb = resumo[int(q)]["ajuste_bytes_b"][0]
        aa = resumo[int(q)]["ajuste_bytes_a"][0]
        ax.plot(xx, aa + bb * xx, color="#d62728", lw=1, label=f"ajuste: {aa:.1f} + {bb:.2f} × atraso")
        ax.set_title(f"q = {q} pacotes")
        ax.set_xlabel("ocupação / taxa de serviço no instante do ping (ms)")
        ax.set_ylabel("RTT do ping (ms)")
        ax.legend(fontsize=8)
    fig.suptitle("Parte 2.2 — RTT do ping contra o atraso de fila (bytes na fila × 8 / 1,5 Mb/s)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "p2-rtt-fila.png"))
    plt.close(fig)

    cols = ["rodada", "rtt_medio", "rtt_dp", "rtt_max", "frac_acima_teto", "fila_media", "fila_max", "ajuste_b_ms_por_pkt",
            "pico_medio", "vale_medio", "razao_vale_pico", "periodo_s", "reducoes", "vazao_mbps", "loadavg"]
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(df[cols].round(3).to_string(index=False))
    for q, r in resumo.items():
        print(f"q = {q}: RTT {r['rtt_medio'][0]:.1f} +- {r['rtt_medio'][1]:.1f} ms (IC95), desvio do ping "
              f"{r['rtt_dp'][0]:.1f} ms | pico {r['pico_medio'][0]:.1f} (BDP+q = {r['bdp_mais_q']:.1f}) | vale/pico "
              f"{r['razao_vale_pico'][0]:.3f} | ajuste {r['ajuste_a_ms'][0]:.1f} + {r['ajuste_b_ms_por_pkt'][0]:.2f}*fila"
              f" | {r['bytes_por_pkt'][0]:.0f} B/pacote na fila | RTT durante {r['rtt_medio_durante'][0]:.1f} vs "
              f"20 + bytes/C = {r['rtt_previsto_bytes'][0]:.1f} | ajuste em ms: {r['ajuste_bytes_a'][0]:.1f} + "
              f"{r['ajuste_bytes_b'][0]:.3f}*atraso")


if __name__ == "__main__":
    main()
