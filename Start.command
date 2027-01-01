#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' || { echo "Install Python 3.9 or later from python.org."; exit 1; }
choice="${1:-}"
if [ -z "$choice" ]; then
  printf '%s\n' 'Founders • seed 42' '1  Offline tests and setup check' '2  Free random demo' '3  Local through day 10' '4  Finish local' '5  GPT paid pilot (2 attempts total)' '6  GPT through day 10 (100 attempts total)' '7  Finish GPT (10,000 attempts total)' '8  Compare completed islands' '9  Watch included local pilot'
  read -r -p "Choose 1–9: " choice
fi
show_file() {
  if [ "$(uname -s)" = Darwin ]; then open "$1"; else echo "Open $PWD/$1"; fi
}
run_game() {
  if [ "$(uname -s)" = Darwin ]; then caffeinate -i python3 -B run.py "$@"; else python3 -B run.py "$@"; fi
}
case "$choice" in
  1)
    python3 -B -m unittest discover -s tests
    git --version || echo 'Install Git for version control.'
    if command -v ollama >/dev/null; then ollama --version || echo 'Open Ollama before local play.'; else echo 'For local AI install Ollama and open it once.'; fi
    exit 0 ;;
  2) mode=demo; run_game demo ;;
  3|4)
    mode=local
    if [ "$choice" = 3 ]; then run_game local --until 10; else run_game local; fi ;;
  5|6|7)
    mode=cloud
    case "$choice" in
      5) days=1; cap=2 ;;
      6) days=10; cap=100 ;;
      7) days=100; cap=10000 ;;
    esac
    echo "Sends simulation prompts to OpenAI through day $days. Paid API, $cap cumulative attempts for seed 42. No dollar cap."
    read -r -p 'Type PAID to continue: ' approval
    [ "$approval" = PAID ] || exit 0
    run_game cloud --paid --until "$days" --max-calls "$cap" ;;
  8)
    run_game compare
    show_file runs/42/comparison.html
    exit 0 ;;
  9) show_file examples/Founders-Pilot.html; exit 0 ;;
  *) echo 'Choose a number from 1 to 9.'; exit 1 ;;
esac
show_file "runs/42/$mode/replay.html"
