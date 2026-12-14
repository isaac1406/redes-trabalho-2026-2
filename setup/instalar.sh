#!/bin/bash
# Parte 1: instala e configura o ambiente (Ubuntu 24.04). Rodar uma vez por maquina/VM.
# Uso: sudo ./setup/instalar.sh
set -e
[ "$EUID" -eq 0 ] || { echo "rode com sudo"; exit 1; }

apt-get update -q
apt-get install -y mininet openvswitch-switch openvswitch-testcontroller iperf iperf3 \
     ethtool git iputils-ping sysstat python3-numpy python3-pandas python3-matplotlib

systemctl enable --now openvswitch-switch || service openvswitch-switch start

# qdiscs (atraso, perda, RED) e algoritmos de congestionamento
for m in sch_netem sch_red tcp_scalable; do
  modprobe "$m" || { apt-get install -y "linux-modules-extra-$(uname -r)" && modprobe "$m"; }
done
# carregar os modulos tambem depois de reiniciar
printf "sch_netem\nsch_red\ntcp_scalable\n" > /etc/modules-load.d/trabalho-redes.conf

# nao reaproveitar ssthresh/cwnd de conexoes anteriores entre rodadas (persistente)
echo "net.ipv4.tcp_no_metrics_save=1" > /etc/sysctl.d/90-trabalho-redes.conf
sysctl -p /etc/sysctl.d/90-trabalho-redes.conf

echo; echo "== Instalacao concluida. Agora rode: sudo ./setup/verificar.sh =="
