# Trabalho de Redes 2026/2 — Bufferbloat e geometria da informação do AIMD

Grupo: _(nomes e DREs)_ · Disciplina: Redes de Computadores, IC/UFRJ · Profs. Daniel Menasché e Heudson Mirandola

Código-base: [`danielsadoc/trabalho-redes-ig`](https://github.com/danielsadoc/trabalho-redes-ig),
pasta `ig_starter/`, copiada no commit `03413b9`.

## Ambiente

Ubuntu 24.04 (VM com 2+ CPUs). Versões exatas usadas: [`setup/ambiente.txt`](setup/ambiente.txt).

```bash
sudo ./setup/instalar.sh     # pacotes, módulos do kernel, sysctl (uma vez por máquina)
sudo ./setup/verificar.sh    # checagens + experimento de 30 s -> figuras/teste.png
```

## Reproduzir

| comando | o que faz | tempo |
|---|---|---|
| `sudo ./run_p2.sh` | Parte 2: Reno, 1,5 Mb/s, RTT 20 ms, q = 20 e 100, 3 repetições | ~20 min |
| `sudo ./run_p4.sh` | Parte 4: Reno, n = 2, B = 100, 10 Mb/s, RTT 40 ms, 3 repetições | ~8 min |
| `sudo ./run_p5.sh` | Parte 5: Reno, p ∈ {2e-4, 1e-3, 5e-3, 2e-2}, 3 repetições | ~40 min |
| `./plot_all.sh` | regenera todos os gráficos de `dados/` em `figuras/`, sem Mininet | segundos |

Os scripts retomam de onde pararam (pulam rodadas que já têm `metadata.json`).
Variáveis: `REPS=5`, `CONFIGS="reno:2:100 cubic:2:100"` (Parte 4), `CCS="reno cubic"` (Parte 5);
use `sudo -E` para repassá-las.

## Organização

```
ig_starter/   código fornecido (+ TODOs detect_backoffs e sync_estimate)
analise/      scripts de análise do grupo (U, I, DIS, razão por ciclo, ajuste de alfa)
dados/pX/<config>/repN/   flow*.csv, queue.csv, ping.txt, iperf_flow*.json, metadata.json
figuras/      gráficos com os nomes pedidos no enunciado
setup/        instalação e verificação do ambiente
```

## Rodadas descartadas

| rodada | motivo |
|---|---|
| — | — |

## Licenças

Código: MIT ([`LICENSE`](LICENSE)). Dados em `dados/`: CC BY 4.0 ([`dados/LICENSE`](dados/LICENSE)).

## Uso de IA

_(declarar aqui e no relatório, conforme a Seção 13 do enunciado)_
