#!/bin/bash
# Confere o ambiente e roda um experimento curto (~1 min). Gera setup/ambiente.txt.
# Uso: sudo ./setup/verificar.sh
cd "$(dirname "$0")/.."
[ "$EUID" -eq 0 ] || { echo "rode com sudo"; exit 1; }
ok=1
falha() { echo "  [FALHA] $1"; ok=0; }

mkdir -p figuras dados
echo "== Ambiente =="
{
  echo "data: $(date -Iseconds)"
  echo "SO: $(. /etc/os-release; echo "$PRETTY_NAME")"
  echo "kernel: $(uname -r)"
  echo "CPUs: $(nproc)   RAM: $(free -h | awk '/Mem:/{print $2}')"
  echo "mininet: $(mn --version 2>&1)"
  echo "iperf3: $(iperf3 --version | head -1)"
  echo "python: $(python3 --version)"
  echo "cc disponiveis: $(sysctl -n net.ipv4.tcp_available_congestion_control)"
  echo "tcp_no_metrics_save: $(sysctl -n net.ipv4.tcp_no_metrics_save)"
} | tee setup/ambiente.txt

echo "== Checagens =="
for m in sch_netem sch_red tcp_scalable; do lsmod | grep -q "^$m" || falha "modulo $m nao carregado"; done
sysctl -n net.ipv4.tcp_available_congestion_control | grep -q reno  || falha "reno indisponivel"
sysctl -n net.ipv4.tcp_available_congestion_control | grep -q cubic || falha "cubic indisponivel"
python3 -c "import numpy, pandas, matplotlib, mininet" 2>/dev/null || falha "modulo python faltando"
[ "$(nproc)" -ge 2 ] || falha "VM com 1 CPU: aumente para 2+ (o Mininet precisa de folga de CPU)"

echo "== Teste curto: 2 fluxos Reno, 30 s =="
mn -c >/dev/null 2>&1
python3 ig_starter/dumbbell.py --n 2 --cc reno --rtt-ms 40 --bw 10 --buffer 100 \
        --stagger 5 --duration 30 --qmon --out dados/teste || falha "dumbbell.py falhou"
mn -c >/dev/null 2>&1
if [ -f dados/teste/metadata.json ]; then
  python3 ig_starter/plot_cwnd.py dados/teste -o figuras/teste.png && echo "  grafico: figuras/teste.png"
  python3 - <<'EOF'
import json, os, pandas as pd
md = json.load(open("dados/teste/metadata.json"))
la = md.get("loadavg_fim", [0])[0]
print(f"  loadavg no fim: {la:.2f} (CPUs: {os.cpu_count()})" + ("  <- CPU perto de saturar!" if la > 0.8*os.cpu_count() else ""))
for f in sorted(os.listdir("dados/teste")):
    if f.startswith("flow") and f.endswith(".csv"):
        d = pd.read_csv(f"dados/teste/{f}")
        print(f"  {f}: {len(d)} amostras, cwnd max {d.cwnd_pkts.max():.0f} pkts, reducoes(ssthresh) {d.ssthresh_pkts.dropna().diff().ne(0).sum()-1}")
EOF
fi
[ $ok -eq 1 ] && echo "== TUDO OK ==" || echo "== HA FALHAS ACIMA =="
