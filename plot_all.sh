#!/bin/bash
# Regenera todos os graficos a partir de dados/ (sem rodar o Mininet). Nao precisa de sudo.
# Uso: ./plot_all.sh
cd "$(dirname "$0")"
mkdir -p figuras
P=ig_starter/plot_cwnd.py
existe() { [ -f "$1/metadata.json" ]; }

# Parte 2 (rep1 e o grafico do relatorio; as demais entram na tabela de RTT)
for q in 20 100; do
  existe dados/p2/q$q/rep1 && python3 $P dados/p2/q$q/rep1 -o figuras/p2-q$q.png
done

# Parte 4
existe dados/p4/reno-n2-B100/rep1 && \
  python3 $P dados/p4/reno-n2-B100/rep1 -o figuras/p4-cwnd-reno-n2-B100.png

# Analises escritas pelo grupo (descomente quando existirem):
# python3 analise/p2_rtt.py         # tabela RTT medio/desvio, q=20 vs q=100   (2.2)
# python3 analise/p4_decomp.py      # figuras/p4-decomp-reno-n2-B100.png + razao U_{m+1}/U_m com IC95% (4.2-4.4)
# python3 analise/p5_scaling.py     # figuras/p5-scaling.png + alfa com IC95%  (5.1)

echo "graficos em figuras/"
