#!/usr/bin/env bash
# Cualificación lite de KDE neon en una overlay desechable.
# Uso: tests/vm/qualify_lite.sh [salida]
# Requiere la base preparada en build/vm-cache/prepared/neon.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
OUTPUT="${1:-build/vm-qualification/results-lite}"
export VM_CACHE_DIR="${VM_CACHE_DIR:-$ROOT/build/vm-cache}"
export VM_PREPARED_DIR="${VM_PREPARED_DIR:-$VM_CACHE_DIR/prepared}"
export VM_RUN_DIR="${VM_RUN_DIR:-$ROOT/build/vm-qualification/vm/run}"
export VM_DISPLAY=none
export VM_GL=off
export VM_GPU=virtio-vga
export VM_CPUS="${VM_CPUS:-4}"
export VM_MEM_MIB="${VM_MEM_MIB:-6144}"
export VM_NET_RESTRICT=off

if [ ! -f "$VM_PREPARED_DIR/neon/disk.qcow2" ]; then
    echo "Falta la base preparada: $VM_PREPARED_DIR/neon/disk.qcow2" >&2
    echo "Prepárala una vez con ./vm neon y ./vm seal neon." >&2
    exit 2
fi
if ! command -v sshpass >/dev/null 2>&1 || ! command -v qemu-system-x86_64 >/dev/null 2>&1; then
    echo "Faltan qemu-full y sshpass." >&2
    exit 2
fi

mkdir -p "$(dirname "$OUTPUT")" "$VM_RUN_DIR" "$ROOT/build/vm-qualification/vm"

ssh_cmd() {
    sshpass -p tester ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
        -o LogLevel=ERROR -o ConnectTimeout=4 -p 2231 tester@127.0.0.1 "$@"
}

echo "== arrancando overlay KDE neon $(date) =="
./vm neon --prepared > build/vm-qualification/vm/qemu-lite-script.log 2>&1 &
qpid=$!
trap 'kill "$qpid" 2>/dev/null || true' EXIT

ready=0
for _ in $(seq 1 90); do
    if ssh_cmd true >/dev/null 2>&1; then ready=1; break; fi
    sleep 4
done
if [ "$ready" -ne 1 ]; then
    echo "SSH no disponible en el invitado." >&2
    tail -30 build/vm-qualification/vm/qemu-lite-script.log >&2 || true
    exit 1
fi

echo "== red del invitado $(date) =="
ssh_cmd 'sudo ip route replace default via 10.0.2.2 dev ens3; sudo sed -i "s/^hosts:.*/hosts: files dns/" /etc/nsswitch.conf; sudo sh -c "grep -q \"127.0.1.1 neon\" /etc/hosts || echo \"127.0.1.1 neon\" >> /etc/hosts"; sudo rm -f /etc/resolv.conf; printf "nameserver 10.0.2.3\nnameserver 1.1.1.1\n" | sudo tee /etc/resolv.conf >/dev/null; sudo systemctl stop systemd-resolved 2>/dev/null || true; echo "Acquire::ForceIPv4 \"true\";" | sudo tee /etc/apt/apt.conf.d/99force-ipv4 >/dev/null; sudo sync'

dns=0
for _ in $(seq 1 20); do
    if ssh_cmd 'getent ahostsv4 archive.ubuntu.com >/dev/null 2>&1'; then dns=1; break; fi
    sleep 2
done
if [ "$dns" -ne 1 ]; then
    echo "El invitado no resuelve IPv4; abortando." >&2
    ssh_cmd 'cat /etc/resolv.conf; ip -4 route; getent ahostsv4 archive.ubuntu.com 2>&1 | head' >&2 || true
    exit 1
fi
ssh_cmd 'rm -f ~/.config/autostart/mttkde-installer.desktop; sudo sync' || true

echo "== qualify.py neon --lite $(date) =="
python3 tests/vm/qualify.py neon --output "$OUTPUT" --poweroff --lite --budget 1800
rc=$?
echo "== qualify rc=$rc $(date) =="

for _ in $(seq 1 60); do
    if ! kill -0 "$qpid" 2>/dev/null; then break; fi
    sleep 2
done
if kill -0 "$qpid" 2>/dev/null; then
    kill "$qpid" 2>/dev/null || true
fi
wait "$qpid" 2>/dev/null || true
trap - EXIT

if [ -f "$OUTPUT/result.json" ]; then
    python3 - "$OUTPUT/result.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
print("result:", data.get("status"))
for phase in data.get("phases", []):
    print(f"  {phase.get('name')}: exit={phase.get('exit_code')} ({phase.get('seconds')}s)")
PY
fi
exit "$rc"