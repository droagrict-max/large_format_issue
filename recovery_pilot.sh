#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

if command -v python3 >/dev/null 2>&1; then
  python3 "$ROOT_DIR/launch_recovery_pilot.py" "$@"
elif command -v python >/dev/null 2>&1; then
  python "$ROOT_DIR/launch_recovery_pilot.py" "$@"
else
  echo "Python 3 was not found. Please install Python 3.10+ and try again." >&2
  if [ -t 0 ]; then
    read -r -p "Press Enter to exit..." _
  fi
  exit 1
fi

if [ -t 0 ]; then
  echo "Recovery engine completed."
  read -r -p "Press Enter to exit..." _
fi
