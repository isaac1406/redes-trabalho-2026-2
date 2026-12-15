#!/usr/bin/env python3
"""Parte 4 — decomposicao pitagorica com dois fluxos Reno (n = 2, B = 100).

Para cada repeticao em dados/p4/reno-n2-B100/rep*:
  4.1  cwnd dos fluxos com as reducoes detectadas  -> figuras/p4-cwnd-reno-n2-B100.png (rep1)
  4.2  U(t), I(t), D_IS(t) e a identidade D = U + I -> figuras/p4-decomp-reno-n2-B100.png (rep1)
  4.3  U imediatamente antes e depois de cada evento de perda, quantos fluxos cortaram
  4.4  razao U_{m+1}/U_m nos ciclos limpos, com IC 95% entre repeticoes
       -> figuras/p4-ciclos-reno-n2-B100.png (todas as repeticoes)
Tabelas: resultados/p4_eventos.csv, resultados/p4_ciclos.csv, resultados/p4_resumo.json

Uso: python3 analise/p4_decomp.py [config]        (config padrao: reno-n2-B100)
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

from comum import DADOS, FIG, RES, estilo, media_ic, t975
import ig_metrics as igm

CFG = sys.argv[1] if len(sys.argv) > 1 else "reno-n2-B100"
BETA = 0.5
plt = estilo()


def descida(df, tb):
    """Minimo da cwnd na descida que comeca logo apos tb (fim da recuperacao)."""
    t = df.t_s.to_numpy()
    c = df.cwnd_pkts.to_numpy(float)
    k = int(np.searchsorted(t, tb))
    j = k
    while j + 1 < len(c) and c[j + 1] <= c[j]:
        j += 1
    return float(t[j]), float(c[j])


def analisa(run):
    flows, meta = igm.load_run(run)
    a = meta["args"]
    n = len(flows)
    mu = np.ones(n)
    bdp = a["bw"] * 1e6 * float(str(a["rtt_ms"]).split(",")[0]) / 1e3 / (1500 * 8)
    c = bdp + a["buffer"]
    t, X, nomes = igm.aligned(flows)
    ativos = np.all(np.isfinite(X) & (X > 0), axis=1)
    dec = igm.decompose_series(X, mu, c)
    erro = float(np.nanmax(np.abs(dec["D"] - dec["U"] - dec["I"])))

    def x_em(tt):
        return X[max(0, np.searchsorted(t, tt, side="right") - 1)]

    srtt = float(np.nanmean([df.srtt_ms[df.t_s > 30].mean() for df in flows.values()])) / 1e3
    reducoes, timeouts, fim = [], 0, {}
    for nm, df in flows.items():
        red, to = igm.detect_backoffs(df.t_s, df.cwnd_pkts, df.ssthresh_pkts)
        timeouts += len(to)
        for tb in red:
            reducoes.append((float(tb), nm))
            fim[(float(tb), nm)] = descida(df, tb)
    t_saida = max(min(tb for tb, nm in reducoes if nm == f) for f in nomes)   # todos fora do slow start
    eventos = igm.group_events(reducoes, srtt)
    s_hat, m_bar = igm.sync_estimate([r for r in reducoes if r[0] > t_saida], n, srtt)
    sens = {f"{k}xRTT": igm.sync_estimate([r for r in reducoes if r[0] > t_saida], n, k * srtt)[0]
            for k in (0.5, 1, 2, 3)}
    w_bar = float(np.nanmean(X[t > t_saida + 5]))
    piso = (2 * w_bar) ** -2

    linhas = []
    for i, e in enumerate(eventos):
        xb = x_em(e["t0"])
        if not np.all(np.isfinite(xb) & (xb > 0)):
            continue
        hits = sorted(e["flows"])
        t_fim = max(fim[(tb, nm)][0] for tb, nm in reducoes if nm in e["flows"] and e["t0"] <= tb <= e["t1"])
        xa = x_em(t_fim).copy()
        for tb, nm in reducoes:
            if nm in e["flows"] and e["t0"] <= tb <= e["t1"]:
                xa[nomes.index(nm)] = fim[(tb, nm)][1]
        maior = nomes[int(np.argmax(xb))]
        linhas.append(dict(evento=i, t=e["t0"], m=len(hits), fluxos="+".join(h.replace("flow", "f") for h in hits),
                           fase="slow start" if e["t0"] <= t_saida else "regime",
                           x_antes=" ".join(str(int(v)) for v in xb), x_depois=" ".join(str(int(v)) for v in xa),
                           soma_antes=float(xb.sum()), U_antes=igm.unfairness(xb, mu), U_depois=igm.unfairness(xa, mu),
                           I_antes=igm.inefficiency(xb, mu, c), D_antes=igm.itakura_saito(xb, igm.optimum(mu, c)),
                           cortou_maior=(maior in e["flows"]) if len(hits) == 1 else None))
    ev = pd.DataFrame(linhas)
    ev["razao_UdUa"] = ev.U_depois / ev.U_antes
    # modelo AIMD: depois do corte medido, aumento aditivo IGUAL para todos ate a soma medida
    # antes do proximo evento -> previsao de U no proximo evento
    prev = [np.nan] * len(ev)
    for k in range(len(ev) - 1):
        xa = np.array(ev.x_depois.iloc[k].split(), float)
        alvo = ev.soma_antes.iloc[k + 1]
        prev[k + 1] = igm.unfairness(xa + (alvo - xa.sum()) / n, mu) if alvo > xa.sum() else np.nan
    ev["U_previsto_AIMD"] = prev

    # ciclos: pares de eventos consecutivos em regime
    reg = ev[ev.fase == "regime"].reset_index(drop=True)
    cic = []
    limpo = True
    for k in range(len(reg) - 1):
        u0, u1 = reg.U_antes[k], reg.U_antes[k + 1]
        if u0 < piso:
            limpo = False
        cic.append(dict(m=k + 1, t=reg.t[k], U_m=u0, U_m1=u1, razao=u1 / u0, m_evento=reg.m[k],
                        U_m1_previsto=reg.U_previsto_AIMD[k + 1],
                        sinc_ambos=bool(reg.m[k] == n and reg.m[k + 1] == n), limpo=bool(limpo and u1 >= piso)))
    cic = pd.DataFrame(cic)
    return dict(meta=meta, c=c, bdp=bdp, t=t, X=X, nomes=nomes, dec=dec, ativos=ativos, erro=erro, srtt=srtt,
                ev=ev, cic=cic, t_saida=t_saida, s_hat=s_hat, m_bar=m_bar, sens=sens, piso=piso, w_bar=w_bar,
                timeouts=timeouts, flows=flows, run=run)


def fig_cwnd(R, path):
    fig, (ax, aq) = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1]))
    cores = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    for j, nm in enumerate(R["nomes"]):
        df = R["flows"][nm]
        ax.plot(df.t_s, df.cwnd_pkts, lw=1, color=cores[j], label=f"{nm} (reno)")
    ax.plot(R["t"], np.nansum(R["X"], axis=1), lw=0.7, color="0.55", label="soma das janelas")
    ax.axhline(R["c"], color="k", ls="--", lw=0.8, label=f"c = BDP + B = {R['c']:.0f} pacotes")
    for _, e in R["ev"].iterrows():
        ax.axvline(e.t, color="#d62728" if e.m == 2 else "0.75", lw=0.8 if e.m == 2 else 0.5, zorder=0)
    ax.plot([], [], color="#d62728", lw=0.8, label="evento: os dois fluxos cortam")
    ax.plot([], [], color="0.75", lw=0.5, label="evento: um fluxo corta")
    ax.set_ylabel("cwnd (pacotes)")
    ax.set_ylim(0, 270)
    ax.legend(fontsize=8, ncol=2, loc="upper right")
    q = pd.read_csv(os.path.join(R["run"], "queue.csv"))
    aq.plot(q.t_s, q.backlog_pkts, lw=0.6, color="0.3")
    aq.set_ylabel("fila (pacotes)")
    aq.set_xlabel("tempo (s)")
    a = R["meta"]["args"]
    fig.suptitle(f"Parte 4.1 — Reno, n = {a['n']}, C = {a['bw']:g} Mb/s, RTT {a['rtt_ms']} ms, B = {a['buffer']} "
                 f"({os.path.basename(R['run'])})", fontsize=10)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_decomp(R, path):
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True, gridspec_kw=dict(height_ratios=[1.6, 1]))
    t, d, ok = R["t"], R["dec"], R["ativos"]
    ax.semilogy(t[ok], d["D"][ok], color="k", lw=1.0, label="$D_{IS}(x\\,\\|\\,x^*)$")
    ax.semilogy(t[ok], d["U"][ok], color="#1f77b4", lw=1.0, label="$\\mathcal{U}$ (injustiça)")
    ax.semilogy(t[ok], d["I"][ok], color="#ff7f0e", lw=0.8, alpha=0.9, label="$\\mathcal{I}$ (ineficiência)")
    ax.axhline(R["piso"], color="0.5", ls=":", lw=0.9, label=f"piso de ruído $(2\\bar w)^{{-2}}$ = {R['piso']:.1e}")
    ev = R["ev"]
    ax.scatter(ev.t, ev.U_antes, s=12, color="#d62728", zorder=5, label="$\\mathcal{U}$ antes de cada evento")
    ax.set_ylim(1e-6, 5)
    ax.set_ylabel("escala log")
    ax.legend(fontsize=8, ncol=2, loc="lower right")
    resid = d["D"] - d["U"] - d["I"]
    ax2.plot(t[ok], d["I"][ok], color="#ff7f0e", lw=0.8, label="$\\mathcal{I}$")
    ax2.axhline(2 * (BETA - np.log(BETA) - 1), color="#ff7f0e", ls="--", lw=0.8,
                label=f"$n(\\beta-\\log\\beta-1)$ = {2 * (BETA - np.log(BETA) - 1):.3f}")
    ax2.set_ylabel("$\\mathcal{I}$ (linear)")
    ax2.set_xlabel("tempo (s)")
    ax2.legend(fontsize=8, loc="upper right")
    ax2.text(0.01, 0.92, f"max |D − (U + I)| = {np.nanmax(np.abs(resid)):.1e}", transform=ax2.transAxes, fontsize=8,
             va="top")
    fig.suptitle(f"Parte 4.2 — decomposição pitagórica, Reno n = 2, B = 100 ({os.path.basename(R['run'])})",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fig_ciclos(RS, path):
    fig, (ax, ax2, ax3) = plt.subplots(1, 3, figsize=(14, 4.2))
    cores = ["#1f77b4", "#ff7f0e", "#2ca02c", "#9467bd", "#8c564b"]
    for j, R in enumerate(RS):
        ev = R["ev"]
        ax.semilogy(range(len(ev)), ev.U_antes, "-o", ms=3, lw=0.8, color=cores[j % 5],
                    label=os.path.basename(R["run"]))
    k0 = 1
    u0 = RS[0]["ev"].U_antes.iloc[k0]
    kk = np.arange(k0, k0 + 6)
    ax.semilogy(kk, u0 * BETA ** (2 * (kk - k0)), "k--", lw=1, label="previsão: fator $\\beta^2$ = 0,25 por ciclo")
    ax.axhline(RS[0]["piso"], color="0.5", ls=":", lw=0.9, label="piso de ruído")
    ax.set_xlabel("evento de perda m (0 = primeiro evento com os dois fluxos, t ≈ 16 s)")
    ax.set_ylabel("$\\mathcal{U}_m$ (antes do evento)")
    ax.legend(fontsize=7)
    allr = pd.concat([R["cic"] for R in RS])
    bins = np.logspace(-3, 3, 25)
    ax2.hist(allr.razao[~allr.sinc_ambos], bins=bins, color="0.7", label="ciclos com evento de 1 fluxo")
    ax2.hist(allr.razao[allr.sinc_ambos], bins=bins, color="#d62728", label="ciclos entre eventos sincronizados")
    ax2.set_xscale("log")
    ax2.axvline(0.25, color="k", ls="--", lw=1, label="$\\beta^2$ = 0,25")
    ax2.axvline(1.0, color="0.4", ls=":", lw=1)
    ax2.set_xlabel("$\\mathcal{U}_{m+1}/\\mathcal{U}_m$ (regime, 3 repetições)")
    ax2.set_ylabel("número de ciclos")
    ax2.legend(fontsize=7)
    ok = np.isfinite(allr.U_m1_previsto)
    ax3.loglog(allr.U_m1_previsto[ok & ~allr.sinc_ambos], allr.U_m1[ok & ~allr.sinc_ambos], "o", ms=3,
               color="0.55", label="ciclos com eventos de 1 fluxo")
    ax3.loglog(allr.U_m1_previsto[ok & allr.sinc_ambos], allr.U_m1[ok & allr.sinc_ambos], "o", ms=4,
               color="#d62728", label="entre eventos sincronizados")
    lim = [1e-5, 2]
    ax3.plot(lim, lim, "k--", lw=0.8, label="y = x")
    ax3.set_xlim(lim)
    ax3.set_ylim(lim)
    ax3.set_xlabel("$\\mathcal{U}_{m+1}$ previsto (MD medida + AI igual)")
    ax3.set_ylabel("$\\mathcal{U}_{m+1}$ medido")
    ax3.legend(fontsize=7)
    fig.suptitle("Parte 4.4 — injustiça antes de cada perda e razão por ciclo", fontsize=10)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    runs = sorted(r for r in glob.glob(os.path.join(DADOS, "p4", CFG, "rep*"))
                  if os.path.exists(os.path.join(r, "metadata.json")))
    if not runs:
        sys.exit(f"nenhuma rodada em dados/p4/{CFG}")
    RS = [analisa(r) for r in runs]
    fig_cwnd(RS[0], os.path.join(FIG, f"p4-cwnd-{CFG}.png"))
    fig_decomp(RS[0], os.path.join(FIG, f"p4-decomp-{CFG}.png"))
    fig_ciclos(RS, os.path.join(FIG, f"p4-ciclos-{CFG}.png"))

    evs, cics, resumo = [], [], {"config": CFG, "repeticoes": {}}
    for R in RS:
        rep = os.path.basename(R["run"])
        ev, cic = R["ev"].assign(rep=rep), R["cic"].assign(rep=rep)
        evs.append(ev)
        cics.append(cic)
        regime = ev[ev.fase == "regime"]
        sinc = regime[regime.m == 2]
        um = regime[regime.m == 1]
        limpos = cic[cic.limpo]
        resumo["repeticoes"][rep] = dict(
            c=R["c"], bdp=R["bdp"], srtt_s=R["srtt"], erro_identidade=R["erro"], t_saida_slow_start=R["t_saida"],
            eventos=int(len(ev)), eventos_regime=int(len(regime)), eventos_sinc=int(len(sinc)),
            s_hat=R["s_hat"], m_bar=R["m_bar"], s_hat_sensibilidade=R["sens"], timeouts=R["timeouts"],
            soma_antes_media=float(regime.soma_antes.mean()), w_bar=R["w_bar"], piso=R["piso"],
            razao_sinc_mediana=float(sinc.razao_UdUa.median()) if len(sinc) else None,
            frac_maior_corta=float(um.cortou_maior.mean()) if len(um) else None,
            U_regime_mediana=float(regime.U_antes.median()),
            ciclos=int(len(cic)), ciclos_limpos=int(len(limpos)),
            razao_geo_limpos=float(np.exp(np.log(limpos.razao).mean())) if len(limpos) else None,
            razao_geo_todos=float(np.exp(np.log(cic.razao).mean())),
            razao_media_todos=float(cic.razao.mean()))
    ev_all = pd.concat(evs)
    cic_all = pd.concat(cics)
    ev_all.to_csv(os.path.join(RES, f"p4_eventos_{CFG}.csv"), index=False, float_format="%.6g")
    cic_all.to_csv(os.path.join(RES, f"p4_ciclos_{CFG}.csv"), index=False, float_format="%.6g")

    # 4.4: IC 95% entre repeticoes (media dos log-razoes de cada repeticao)
    lim = cic_all[cic_all.limpo]
    por_rep = [np.log(g.razao).mean() for _, g in lim.groupby("rep")]
    m_log, h_log = media_ic(por_rep)
    m_all, h_all = media_ic(np.log(lim.razao))
    s_rep = [np.log(g.razao[(g.razao > 0) & np.isfinite(g.razao)]).mean() for _, g in cic_all.groupby("rep")]
    ms_log, hs_log = media_ic(s_rep)
    sinc_c = cic_all[cic_all.sinc_ambos & (cic_all.U_m > 0) & (cic_all.U_m1 > 0)]
    ms_s, hs_s = media_ic(np.log(sinc_c.razao))
    pos = np.isfinite(cic_all.U_m1_previsto) & (cic_all.U_m1_previsto > 0) & (cic_all.U_m1 > 0)
    resumo["razao_ciclo"] = dict(
        ciclos_limpos=int(len(lim)), ciclos_total=int(len(cic_all)),
        geo_entre_reps=float(np.exp(m_log)), ic95_entre_reps=[float(np.exp(m_log - h_log)), float(np.exp(m_log + h_log))],
        geo_ciclos=float(np.exp(m_all)), ic95_ciclos=[float(np.exp(m_all - h_all)), float(np.exp(m_all + h_all))],
        aritm_ciclos=media_ic(lim.razao),
        geo_todos_entre_reps=float(np.exp(ms_log)), ic95_todos=[float(np.exp(ms_log - hs_log)), float(np.exp(ms_log + hs_log))],
        ciclos_sinc_ambos=int(len(sinc_c)),
        corr_log_previsto=float(np.corrcoef(np.log(cic_all.U_m1_previsto[pos]), np.log(cic_all.U_m1[pos]))[0, 1]),
        mediana_razao_medido_previsto=float(np.median(cic_all.U_m1[pos] / cic_all.U_m1_previsto[pos])),
        frac_previsto_exato=float(np.mean(np.isclose(cic_all.U_m1[pos], cic_all.U_m1_previsto[pos], rtol=1e-9))),
        n_previsto=int(pos.sum()),
        sinc_ic95=[float(np.exp(ms_s - hs_s)), float(np.exp(ms_s + hs_s))],
        sinc_razoes=[float(v) for v in sinc_c.razao],
        geo_sinc_ambos=float(np.exp(np.log(sinc_c.razao).mean())) if len(sinc_c) else None)
    with open(os.path.join(RES, f"p4_resumo_{CFG}.json"), "w") as fh:
        json.dump(resumo, fh, indent=2, ensure_ascii=False, default=float)

    print(f"Parte 4 — {CFG}: {len(RS)} repeticoes")
    for rep, r in resumo["repeticoes"].items():
        print(f"  {rep}: identidade {r['erro_identidade']:.1e} | eventos {r['eventos']} (regime {r['eventos_regime']}, "
              f"sinc {r['eventos_sinc']}) | s_hat {r['s_hat']:.2f} | soma antes {r['soma_antes_media']:.1f} de c = "
              f"{r['c']:.1f} | ciclos limpos {r['ciclos_limpos']}/{r['ciclos']} | timeouts {r['timeouts']}")
    rc = resumo["razao_ciclo"]
    print(f"  razao U_m+1/U_m (ciclos limpos, n = {rc['ciclos_limpos']}): media geometrica {rc['geo_ciclos']:.2f} "
          f"IC95 [{rc['ic95_ciclos'][0]:.2f}, {rc['ic95_ciclos'][1]:.2f}]; entre reps {rc['geo_entre_reps']:.2f} "
          f"IC95 [{rc['ic95_entre_reps'][0]:.2f}, {rc['ic95_entre_reps'][1]:.2f}]  (previsao 0,25)")
    print(f"  ciclos entre eventos sincronizados: {rc['ciclos_sinc_ambos']} (media geometrica "
          f"{rc['geo_sinc_ambos']:.2f}, IC95 [{rc['sinc_ic95'][0]:.2f}, {rc['sinc_ic95'][1]:.2f}])")
    print(f"  modelo AIMD (MD medida + AI igual): corr(log previsto, log medido) = {rc['corr_log_previsto']:.3f}, "
          f"mediana medido/previsto = {rc['mediana_razao_medido_previsto']:.2f}, "
          f"exato em {100 * rc['frac_previsto_exato']:.0f}% de {rc['n_previsto']} ciclos")


if __name__ == "__main__":
    main()
