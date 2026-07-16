import argparse
import json
from pathlib import Path

from backend.print_recovery import PrintJobPlan, RecoveryEngine, PrintJobManifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Demonstrate a recovery-strip based print resume workflow")
    parser.add_argument("--total-bands", type=int, default=12)
    parser.add_argument("--band-height-mm", type=float, default=5.0)
    parser.add_argument("--overlap-bands", type=int, default=1)
    parser.add_argument("--recovery-margin-mm", type=float, default=10.0)
    parser.add_argument("--interrupt-after-band", type=int, default=5)
    parser.add_argument("--state-file", type=str, default="/tmp/print-recovery-state.json")
    parser.add_argument("--manifest-file", type=str, default="/tmp/print-recovery-manifest.json")
    parser.add_argument("--journal-file", type=str, default="/tmp/print-recovery-journal.json")
    args = parser.parse_args()

    manifest = PrintJobManifest(
        job_name="demo-job",
        total_bands=args.total_bands,
        band_height_mm=args.band_height_mm,
        overlap_bands=args.overlap_bands,
        recovery_margin_mm=args.recovery_margin_mm,
    )
    manifest.save_to(args.manifest_file)

    job = PrintJobPlan(total_bands=manifest.total_bands, band_height_mm=manifest.band_height_mm, overlap_bands=manifest.overlap_bands)
    engine = RecoveryEngine(job, recovery_margin_mm=manifest.recovery_margin_mm)
    engine.attach_journal(args.journal_file)
    engine.attach_state(args.state_file)
    result = engine.simulate_print(interrupt_after_band=args.interrupt_after_band)
    engine.save_state(args.state_file)
    recovery = engine.recover_from_last_checkpoint()

    print(json.dumps({
        "simulation": result,
        "recovery": recovery,
        "state_file": args.state_file,
        "manifest_file": args.manifest_file,
        "journal_file": args.journal_file,
    }, indent=2))


if __name__ == "__main__":
    main()
