import json
import os
import sys
from pathlib import Path

from backend.print_recovery import PrintJobManifest, PrintJobPlan, RecoveryEngine


def run_simple_ui(manifest_path: str, interrupt_after_band: int, state_file: str, journal_file: str) -> dict:
    manifest = PrintJobManifest.load_from(manifest_path)
    job = PrintJobPlan(
        total_bands=manifest.total_bands,
        band_height_mm=manifest.band_height_mm,
        overlap_bands=manifest.overlap_bands,
    )
    engine = RecoveryEngine(job, recovery_margin_mm=manifest.recovery_margin_mm)
    engine.attach_journal(journal_file)
    engine.attach_state(state_file)
    result = engine.simulate_print(interrupt_after_band=interrupt_after_band)
    engine.save_state(state_file)
    recovery = engine.recover_from_last_checkpoint()
    return {
        "simulation": result,
        "recovery": recovery,
        "state_file": state_file,
        "journal_file": journal_file,
        "manifest": {
            "job_name": manifest.job_name,
            "total_bands": manifest.total_bands,
            "band_height_mm": manifest.band_height_mm,
            "overlap_bands": manifest.overlap_bands,
            "recovery_margin_mm": manifest.recovery_margin_mm,
        },
    }


if __name__ == "__main__":
    manifest_path = sys.argv[1] if len(sys.argv) > 1 else "example_manifest.json"
    interrupt_after_band = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    state_file = sys.argv[3] if len(sys.argv) > 3 else "/tmp/print-recovery-state.json"
    journal_file = sys.argv[4] if len(sys.argv) > 4 else "/tmp/print-recovery-journal.json"
    print(json.dumps(run_simple_ui(manifest_path, interrupt_after_band, state_file, journal_file), indent=2))
