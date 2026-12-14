#!/bin/bash
# Parte 5: um fluxo, perda aleatoria p no gargalo. 4 valores de p x REPS x 200 s (~40 min).
# --loss e em PORCENTO: 0.02% = 2e-4, 0.1% = 1e-3, 0.5% = 5e-3, 2% = 2e-2.
# Uso: sudo ./run_p5.sh   |   CCS="reno cubic scalable" sudo -E ./run_p5.sh  (bonus B11/B12)
set -e
cd "$(dirname "$0")"
REPS=${REPS:-3}
CCS=${CCS:-reno}
declare -A NOME=( [0.02]=p2e-4 [0.1]=p1e-3 [0.5]=p5e-3 [2]=p2e-2 )
for cc in $CCS; do
  for rep in $(seq 1 "$REPS"); do                 # repeticao no laco de fora: se parar no meio,
    for loss in 0.02 0.1 0.5 2; do                # ja ha pelo menos 1 rodada de cada p
      out="dados/p5/${cc}-${NOME[$loss]}/rep${rep}"
      [ -f "$out/metadata.json" ] && continue
      mn -c >/dev/null 2>&1 || true
      python3 ig_starter/dumbbell.py --n 1 --cc "$cc" --rtt-ms 100 --bw 50 --buffer 2000 \
              --loss "$loss" --duration 200 --out "$out"
    done
  done
done
mn -c >/dev/null 2>&1 || true
chown -R "${SUDO_USER:-$USER}" dados 2>/dev/null || true
