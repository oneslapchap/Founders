#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"

if [[ ${1:-} == --install ]]; then
    shortcut="$PWD/Founders GPU.desktop"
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
    if [[ -f runs/overnight.lock ]]; then
        name=$(<runs/overnight.lock)
        if [[ $name =~ ^overnight-[0-9]+-[a-zA-Z0-9]+$ ]]; then
            log="runs/$name"
        fi
    fi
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

export FOUNDERS_CONCURRENCY=${FOUNDERS_CONCURRENCY:-256}
if [[ ! $FOUNDERS_CONCURRENCY =~ ^[1-9][0-9]{0,2}$ ]] || (( FOUNDERS_CONCURRENCY > 256 )); then
    echo "Set FOUNDERS_CONCURRENCY to an integer from 1 to 256."
    exit 1
fi

if [[ ${1:-} != --job ]]; then
    exec python3 -B launcher.py --gpu
fi

seed=$2
years=$3
model=$4
echo "Copy runs/$seed/server/ to your Mac to build the replay."
echo "Checking for a loaded model. Cold starts can take several minutes."
echo "Close this window to leave the simulation running. Reopen to view progress."
echo "Startup details are in runs/vllm.log."
log=$(mktemp "runs/overnight-$seed-XXXXXXXX")
echo "Simulation log is $log"
export FOUNDERS_JOB_LOG="${log##*/}"
echo "Seed $seed · $model · through year $years · up to $FOUNDERS_CONCURRENCY concurrent decisions" >> "$log"
nohup setsid .venv/bin/python -u overnight.py --seed "$seed" --until "$years" --model "$model" \
    --hours 48 --hourly 1.39 --concurrency "$FOUNDERS_CONCURRENCY" --archive-only --keep-warm \
    </dev/null >>"$log" 2>&1 &
job=$!
tail -n +1 --pid="$job" -F "$log"
wait "$job" || echo "Simulation stopped with an error. Check $log and runs/vllm.log."
read -rp "Press Enter to close. "
