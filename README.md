# Trabalho de Redes 2026/2 — Bufferbloat e geometria da informação do AIMD

Grupo 10: Isaac Maiolino Vianna (124023330), Rafael Mello dos Santos (124016171), Carlos Felipe dos Santos Pereira (124053979), Felipe de Oliveira Alves Ferreira (124045471), Rodrigo dos Reis Marques (123585711) · Disciplina: Redes de Computadores, IC/UFRJ · Profs. Daniel Menasché e Heudson Mirandola

Código-base: [`danielsadoc/trabalho-redes-ig`](https://github.com/danielsadoc/trabalho-redes-ig),
pasta `ig_starter/`, copiada no commit `03413b9`. O grupo implementou `detect_backoffs`,
`group_events` e `sync_estimate` em `ig_starter/ig_metrics.py`.

## Resultados principais

| Parte | Resultado | Gráfico |
|---|---|---|
| 2 | RTT médio 132,1 ± 1,2 ms (q = 20) contra 593,5 ± 3,8 ms (q = 100), mesma vazão (1,42 Mb/s) | `p2-q20.png`, `p2-q100.png`, `p2-rtt-fila.png` |
| 3 | U(8,2) = U(4,1) = 0,4463; I(4,1) = 0,3863; U(λx) = U(x) com erro < 1e-13 | — |
| 4 | D = U + I com erro 2,4e-15; perda sincronizada não muda U (mediana 1,00); entre eventos sincronizados U cai por 0,25 [0,21; 0,31]; com todos os ciclos, 0,94 [0,78; 1,13] (perdas dessincronizadas, ŝ ≈ 0,26–0,42) | `p4-cwnd-reno-n2-B100.png`, `p4-decomp-reno-n2-B100.png`, `p4-ciclos-reno-n2-B100.png` |
| 5 | inclinação −0,502 ± 0,024, α̂ = 1,99 ± 0,10 (Reno: 2); constante 1,21 (Mathis: 1,22) | `p5-scaling.png` |

## Ambiente

Ubuntu Server 24.04.5 LTS em VirtualBox 7.2.4 (4 vCPUs, 4 GB), kernel 6.8.0-155-generic,
Mininet 2.3.0, iperf 3.16, Python 3.12.3. Registro completo: [`setup/ambiente.txt`](setup/ambiente.txt);
cada rodada grava versões, comandos `tc`, data e commit no seu `metadata.json`.

```bash
sudo ./setup/instalar.sh     # pacotes, módulos do kernel (netem, red, scalable), sysctl
sudo ./setup/verificar.sh    # checagens + experimento de 30 s -> figuras/teste.png
```

## Reproduzir

| comando | o que faz | tempo |
|---|---|---|
| `sudo ./run_p2.sh` | Parte 2: Reno, 1,5 Mb/s, RTT 20 ms, q = 20 e 100, 3 repetições | ~22 min |
| `sudo ./run_p4.sh` | Parte 4: Reno, n = 2, B = 100, 10 Mb/s, RTT 40 ms, fluxos a cada 15 s, 3 repetições | ~8 min |
| `sudo ./run_p5.sh` | Parte 5: Reno, 50 Mb/s, RTT 100 ms, p ∈ {2e-4, 1e-3, 5e-3, 2e-2}, 3 repetições | ~45 min |
| `./plot_all.sh` | regenera **todos** os gráficos e tabelas a partir de `dados/`, sem Mininet nem sudo | ~1 min |

Os `run_p*.sh` retomam de onde pararam (pulam rodadas que já têm `metadata.json`).
Variáveis: `REPS=5`, `CONFIGS="reno:2:100 cubic:2:100"` (Parte 4), `CCS="reno cubic"` (Parte 5); use `sudo -E`.
Para só analisar (sem VM): `git clone` + `pip install numpy pandas matplotlib` + `./plot_all.sh`.

### Como cada gráfico é gerado

| arquivo em `figuras/` | script | pergunta |
|---|---|---|
| `p2-q20.png`, `p2-q100.png` | `ig_starter/plot_cwnd.py dados/p2/qQ/rep1` | 2.2, 2.3 |
| `p2-rtt-fila.png` | `analise/p2_analise.py` | 2.2 |
| `p4-cwnd-reno-n2-B100.png` | `analise/p4_decomp.py` (rep1, com os eventos detectados) | 4.1 |
| `p4-decomp-reno-n2-B100.png` | `analise/p4_decomp.py` (rep1) | 4.2 |
| `p4-ciclos-reno-n2-B100.png` | `analise/p4_decomp.py` (3 repetições) | 4.3, 4.4 |
| `p5-scaling.png` | `analise/p5_scaling.py` | 5.1 |

Tabelas em `resultados/`: `p2_rodadas.csv`, `p2_resumo.json`, `parte3.txt`, `p4_eventos_*.csv`,
`p4_ciclos_*.csv`, `p4_resumo_*.json`, `p5_rodadas.csv`, `p5_resumo.json`.

## Organização

```
ig_starter/   código fornecido (+ detect_backoffs, group_events, sync_estimate implementados)
analise/      análises do grupo; comum.py tem caminhos e IC 95% (t de Student)
dados/pX/<config>/repN/   flow*.csv, queue.csv, ping.txt, iperf_flow*.json, metadata.json
figuras/      gráficos com os nomes pedidos no enunciado
resultados/   tabelas geradas pelas análises
setup/        instalação e verificação do ambiente
```

## Detecção de perdas (decisão de método)

Uma redução de janela é marcada quando o `ssthresh` muda **ou** quando a cwnd desce (amostras
seguidas sem subir) até menos de 80% do pico. A segunda regra é necessária: nos nossos dados o
`ssthresh` não muda quando a janela no corte repete a do corte anterior (Parte 2, q = 20: em 84 a 96
dos ~120 cortes de cada rodada o `ssthresh` continua 11). Só com o `ssthresh` detectaríamos 23–35 deles. Timeouts
(cwnd ≤ 2) são contados à parte. Eventos agrupam reduções de fluxos diferentes dentro de 1 RTT
medido (srtt médio ≈ 137 ms); a sensibilidade de ŝ a 0,5–3 RTT está em `resultados/p4_resumo_*.json`.

## Sanidade e rodadas descartadas

Nenhuma rodada foi descartada: as 21 rodadas passaram nas checagens de `analise/sanidade.py` e
`analise/sanidade_p5.py` (fila máxima = buffer, vazão compatível com C, CPU abaixo de 80%).
Observações registradas: na Parte 2 com q = 20, 0,4–0,8% dos pings passam de 20 + 8q ms (picos
isolados atribuídos ao escalonamento da VM); na Parte 4 o loadavg chegou a 3,06 e 3,14 de 4 CPUs
em duas rodadas, mas a vazão bateu com C.

## Licenças

Código: MIT ([`LICENSE`](LICENSE)). Dados em `dados/`: CC BY 4.0 ([`dados/LICENSE`](dados/LICENSE)).

## Uso de IA

O grupo usou ferramentas de inteligência artificial como apoio para escrever o código de análise, gerar os
gráficos e revisar o texto do relatório. Os experimentos foram rodados pelo grupo e todos os números vêm dos
dados brutos deste repositório. O grupo revisou todo o conteúdo e se responsabiliza por ele.
