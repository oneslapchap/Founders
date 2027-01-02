#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"

if [[ ${1:-} == --install ]]; then
    desktop="$HOME/Desktop"
    if command -v xdg-user-dir >/dev/null; then
        desktop=$(xdg-user-dir DESKTOP)
    fi
    mkdir -p "$desktop"
    shortcut="$desktop/Founders GPU.desktop"
    cat > "$shortcut" <<ENTRY
[Desktop Entry]
Type=Application
Name=Founders GPU
Comment=Start or monitor the Founders civilization simulation
Icon=applications-games
Path=$PWD
Exec=/bin/bash ./Start-Linux.sh
Terminal=true
Categories=Game;
ENTRY
    chmod +x "$shortcut"
    if command -v gio >/dev/null; then
        gio set "$shortcut" metadata::trusted true 2>/dev/null || true
        checksum=$(sha256sum < "$shortcut")
        gio set "$shortcut" metadata::xfce-exe-checksum "${checksum%% *}" 2>/dev/null || true
    fi
    echo "Installed $shortcut"
    exit
fi

mkdir -p runs
log=overnight.log
printf '\033]0;Founders GPU\007\n  FOUNDERS  ·  GPU civilization\n\n'
if ! flock -n runs/overnight.lock true; then
    echo "A supervised job is already running. Close this window to leave it running."
    if [[ -f $log ]]; then
        exec tail -n 15 -F "$log"
    fi
    read -rp "See runs/vllm.log for startup details. Press Enter to close. "
    exit
fi

if [[ ! -x .venv/bin/python || ! -x .venv/bin/vllm ]]; then
    read -rp "Install vLLM as described in SERVER.md. Press Enter to close. "
    exit 1
fi

echo "  Enter   Start or resume seed 42 through year 1000"
echo "  M       Open the regular Founders menu"
echo "  Q       Quit"
echo
echo "  Qwen3 8B · 64 concurrent decisions · 48 hour limit · archive only"
echo "  Cost estimates assume USD 1.39/hour. Stop the rental separately."
echo "  Copy runs/42/server/ to your Mac to build the replay."
echo
read -rp "Choose [Enter/M/Q] " choice
case "$choice" in
    m|M) exec python3 -B launcher.py ;;
    "") ;;
    *) exit 0 ;;
esac

echo "Starting vLLM. The first startup can take several minutes."
echo "Close this window to leave the simulation running. Reopen to view progress."
echo "Startup details are in runs/vllm.log."
touch "$log"
nohup setsid .venv/bin/python -u overnight.py --seed 42 --until 1000 \
    --hours 48 --hourly 1.39 --concurrency 64 --archive-only \
    </dev/null >>"$log" 2>&1 &
job=$!
tail -n 5 --pid="$job" -F "$log"
wait "$job" || echo "Simulation stopped with an error. Check overnight.log and runs/vllm.log."
read -rp "Press Enter to close. "
