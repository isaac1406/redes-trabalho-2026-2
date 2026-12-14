#!/bin/bash
# Parte 2: bufferbloat, um fluxo Reno, q = 20 e q = 100, REPS repeticoes (~3,5 min cada).
# Uso: sudo ./run_p2.sh        (REPS=1 sudo -E ./run_p2.sh para um teste rapido)
set -e
cd "$(dirname "$0")"
REPS=${REPS:-3}
for rep in $(seq 1 "$REPS"); do
  for q in 20 100; do
    out="dados/p2/q${q}/rep${rep}"
    [ -f "$out/metadata.json" ] && continue        # retoma de onde parou
    mn -c >/dev/null 2>&1 || true
    python3 ig_starter/dumbbell.py --n 1 --cc reno --rtt-ms 20 --bw 1.5 --buffer "$q" \
            --duration 200 --qmon --ping --out "$out"
  done
done
mn -c >/dev/null 2>&1 || true
chown -R "${SUDO_USER:-$USER}" dados 2>/dev/null || true
