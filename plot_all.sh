#!/bin/bash
# Regenera TODOS os graficos e tabelas a partir de dados/ (sem rodar o Mininet). Nao precisa de sudo.
# Requer: python3 com numpy, pandas e matplotlib.
# Uso: ./plot_all.sh
set -e
cd "$(dirname "$0")"
mkdir -p figuras resultados
P=ig_starter/plot_cwnd.py
existe() { [ -f "$1/metadata.json" ]; }

echo "== Parte 2: graficos obrigatorios (rep1) =="
for q in 20 100; do
  existe dados/p2/q$q/rep1 && python3 $P dados/p2/q$q/rep1 -o figuras/p2-q$q.png
done
echo "== Parte 2: tabela de RTT, relacao RTT x fila, pico/vale (2.2-2.4) =="
python3 analise/p2_analise.py

echo "== Parte 3: contas com o ig_metrics.py (3.1, 3.2, B3) e teste B4 =="
python3 analise/parte3.py
python3 analise/test_ig_metrics.py

echo "== Parte 4: cwnd com eventos (4.1), decomposicao (4.2), eventos (4.3), razao por ciclo (4.4) =="
python3 analise/p4_decomp.py reno-n2-B100

echo "== Parte 5: lei de escala e alfa (5.1, 5.2) =="
python3 analise/p5_scaling.py

echo "== Sanidade (CPU, vazao, fila, RTT) =="
python3 analise/sanidade.py
python3 analise/sanidade_p5.py

echo "graficos em figuras/, tabelas em resultados/"
