import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict

from backend.print_recovery import PrintJobManifest, PrintJobPlan, RecoveryEngine, SecondBrain
from backend.print_recovery.printer_integration import get_printer_controller


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.__dict__.get("extra"):
            payload["extra"] = record.__dict__["extra"]
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def _confirm_action(message: str) -> bool:
    response = input(f"{message} [y/N]: ").strip().lower()
    return response in {"y", "yes"}


def configure_logging(level: str = "INFO", log_file: str | None = None) -> None:
    logger = logging.getLogger()
    logger.setLevel(level.upper())
    handler = logging.StreamHandler(sys.stdout) if log_file is None else logging.FileHandler(log_file, encoding="utf-8")
    handler.setFormatter(JsonLogFormatter())
    logger.handlers[:] = [handler]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Host-side recovery workflow for large-format print jobs")
    parser.add_argument("--manifest", type=str, help="Path to the job manifest JSON file")
    parser.add_argument("--state-file", type=str, default="recovery_state.json", help="Path to save or read the print state")
    parser.add_argument("--journal-file", type=str, default="recovery_journal.json", help="Path to save or read the recovery journal")
    parser.add_argument("--interrupt-after-band", type=int, default=3, help="Simulate interruption after this band")
    parser.add_argument("--status", action="store_true", help="Report last known print progress from state/journal")
    parser.add_argument("--confirm", action="store_true", help="Prompt for confirmation before executing the recovery workflow")
    parser.add_argument("--heartbeat-file", type=str, default="recovery_heartbeat.json", help="Path to write heartbeat or service health state")
    parser.add_argument("--print-to-printer", action="store_true", help="Send print bands to the configured printer interface")
    parser.add_argument("--printer-name", type=str, default=None, help="Optional printer name for Windows printer integration")
    parser.add_argument("--log-level", type=str, default="INFO", help="Logging level")
    parser.add_argument("--log-file", type=str, default=None, help="Optional path to write logs to a file")
    return parser


def run_status(state_file: str, journal_file: str) -> Dict[str, Any]:
    engine = RecoveryEngine(PrintJobPlan(total_bands=1, band_height_mm=1.0, overlap_bands=0))
    engine.attach_journal(journal_file)
    engine.load_state(state_file)

    if not engine.completed_bands:
        return {
            "status": "no_progress",
            "message": "No completed bands were recorded in state or journal.",
            "state_file": state_file,
            "journal_file": journal_file,
        }

    recovery = engine.recover_from_last_checkpoint()
    return {
        "status": "ok",
        "last_completed_band": engine.completed_bands[-1],
        "completed_bands": engine.completed_bands,
        "recovery_plan": recovery,
        "state_file": state_file,
        "journal_file": journal_file,
    }


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    configure_logging(level=args.log_level, log_file=args.log_file)

    if args.status:
        report = run_status(args.state_file, args.journal_file)
        logging.info("Status report generated", extra={"report": report})
        print(json.dumps(report, indent=2))
        return

    if args.manifest is None:
        raise ValueError("Manifest path is required unless --status is used.")

    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        logging.error("Manifest not found", extra={"manifest_path": str(manifest_path)})
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    if args.confirm and not _confirm_action(f"Run recovery workflow for '{manifest_path}'?"):
        print("Aborted.")
        return

    manifest = PrintJobManifest.load_from(manifest_path)
    job = PrintJobPlan(
        total_bands=manifest.total_bands,
        band_height_mm=manifest.band_height_mm,
        overlap_bands=manifest.overlap_bands,
    )

    engine = RecoveryEngine(job, recovery_margin_mm=manifest.recovery_margin_mm)
    engine.attach_journal(args.journal_file)
    engine.attach_state(args.state_file)
    engine.attach_heartbeat(args.heartbeat_file)
    engine.load_state(args.state_file)

    if args.print_to_printer:
        printer = get_printer_controller(args.printer_name)
        printer.connect()
        result = engine.resume_print(printer)
        printer.disconnect()
    else:
        result = engine.simulate_print(interrupt_after_band=args.interrupt_after_band)

    engine.save_state(args.state_file)
    recovery = engine.recover_from_last_checkpoint()

    advice = SecondBrain(manifest, engine).inspect(result, recovery)

    payload = {
        "simulation": result,
        "recovery": recovery,
        "advice": advice,
        "state_file": args.state_file,
        "journal_file": args.journal_file,
        "manifest": {
            "job_name": manifest.job_name,
            "total_bands": manifest.total_bands,
            "band_height_mm": manifest.band_height_mm,
            "overlap_bands": manifest.overlap_bands,
            "recovery_margin_mm": manifest.recovery_margin_mm,
        },
    }
    logging.info("Recovery workflow complete", extra={"result": payload})
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
