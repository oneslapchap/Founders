#!/bin/bash
set -eu
cd "$(dirname "$0")"
# Finder launches Terminal without some shell profile settings.
export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
  echo "Install Python 3.9 or later from python.org and reopen Terminal. See MAC.md."
  exit 1
fi
exec python3 -B launcher.py "$@"
