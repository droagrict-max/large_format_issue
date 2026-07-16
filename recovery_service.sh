#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

if command -v python3 >/dev/null 2>&1; then
  python3 -m backend.print_recovery.service --manifest "$ROOT_DIR/example_manifest.json" --state-file "$ROOT_DIR/recovery_state.json" --journal-file "$ROOT_DIR/recovery_journal.json" --heartbeat-file "$ROOT_DIR/recovery_heartbeat.json"
elif command -v python >/dev/null 2>&1; then
  python -m backend.print_recovery.service --manifest "$ROOT_DIR/example_manifest.json" --state-file "$ROOT_DIR/recovery_state.json" --journal-file "$ROOT_DIR/recovery_journal.json" --heartbeat-file "$ROOT_DIR/recovery_heartbeat.json"
else
  echo "Python 3 was not found. Please install Python 3.10+ and try again." >&2
  exit 1
fi