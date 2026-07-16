import json
import os
import sys
from pathlib import Path

from backend.print_recovery.simple_ui import run_simple_ui


def run_app(manifest_path: str, interrupt_after_band: int, state_file: str, journal_file: str) -> dict:
    return run_simple_ui(manifest_path, interrupt_after_band, state_file, journal_file)


if __name__ == "__main__":
    manifest_path = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[2] / "example_manifest.json")
    interrupt_after_band = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    state_file = sys.argv[3] if len(sys.argv) > 3 else str(Path(__file__).resolve().parents[2] / "recovery_state.json")
    journal_file = sys.argv[4] if len(sys.argv) > 4 else str(Path(__file__).resolve().parents[2] / "recovery_journal.json")
    print(json.dumps(run_app(manifest_path, interrupt_after_band, state_file, journal_file), indent=2))
