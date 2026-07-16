import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from backend.print_recovery.simple_ui import run_simple_ui


def main() -> None:
    manifest_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "example_manifest.json")
    interrupt_after_band = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    state_file = sys.argv[3] if len(sys.argv) > 3 else str(ROOT / "recovery_state.json")
    journal_file = sys.argv[4] if len(sys.argv) > 4 else str(ROOT / "recovery_journal.json")
    result = run_simple_ui(manifest_path, interrupt_after_band, state_file, journal_file)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
