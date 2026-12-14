#!/bin/bash
# Parte 4 (obrigatoria): Reno, n = 2, B = 100, C = 10 Mb/s, RTT 40 ms, inicios a cada 15 s.
# Duracao: 120 s apos o ultimo fluxo (~2,5 min por rodada).
# Uso: sudo ./run_p4.sh   |   CONFIGS="reno:2:100 cubic:2:100 reno:3:20" sudo -E ./run_p4.sh
set -e
cd "$(dirname "$0")"
REPS=${REPS:-3}
CONFIGS=${CONFIGS:-"reno:2:100"}      # cc:n:B  (bonus B7/B8: acrescente aqui)
for cfg in $CONFIGS; do
  IFS=: read -r cc n B <<< "$cfg"
  for rep in $(seq 1 "$REPS"); do
    out="dados/p4/${cc}-n${n}-B${B}/rep${rep}"
    [ -f "$out/metadata.json" ] && continue
    mn -c >/dev/null 2>&1 || true
    python3 ig_starter/dumbbell.py --n "$n" --cc "$cc" --rtt-ms 40 --bw 10 --buffer "$B" \
            --stagger 15 --duration 120 --qmon --out "$out"
  done
done
mn -c >/dev/null 2>&1 || true
chown -R "${SUDO_USER:-$USER}" dados 2>/dev/null || true
