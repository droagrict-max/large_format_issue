from __future__ import annotations

import argparse
import json
import logging
import signal
import sys
import threading
from pathlib import Path
from typing import Optional

from backend.print_recovery import PrintJobManifest, PrintJobPlan, RecoveryEngine, SecondBrain
from backend.print_recovery.printer_integration import get_printer_controller

logger = logging.getLogger(__name__)


class RecoveryService:
    def __init__(self, manifest_path: Path, state_file: Path, journal_file: Path, heartbeat_file: Path, printer_name: Optional[str] = None) -> None:
        self.manifest_path = manifest_path
        self.state_file = state_file
        self.journal_file = journal_file
        self.heartbeat_file = heartbeat_file
        self.printer_name = printer_name
        self._stop_event = threading.Event()
        self.engine: Optional[RecoveryEngine] = None
        self.printer = None

    def start(self) -> None:
        manifest = PrintJobManifest.load_from(self.manifest_path)
        job = PrintJobPlan(
            total_bands=manifest.total_bands,
            band_height_mm=manifest.band_height_mm,
            overlap_bands=manifest.overlap_bands,
        )
        self.engine = RecoveryEngine(job, recovery_margin_mm=manifest.recovery_margin_mm)
        self.engine.attach_journal(self.journal_file)
        self.engine.attach_state(self.state_file)
        self.engine.attach_heartbeat(self.heartbeat_file)
        self.engine.load_state(self.state_file)

        self.printer = get_printer_controller(self.printer_name)
        self.printer.connect()

        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)

        logger.info("Recovery service started", extra={"manifest": manifest.job_name})
        self._run_loop()

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            if self.engine is None:
                break
            recovery = self.engine.recover_from_last_checkpoint()
            logger.info("Recovery service heartbeat", extra={"recovery": recovery})
            self.engine.write_heartbeat(event="service_heartbeat")

            if recovery["bands_to_reprint"]:
                result = self.engine.resume_print(self.printer, stop_event=self._stop_event)
                logger.info("Recovery print pass completed", extra={"result": result})
                self.engine.save_state(self.state_file)
                self.engine.write_heartbeat(event="service_run_complete")

            self._stop_event.wait(timeout=30)

        logger.info("Recovery service stopped")
        if self.printer is not None:
            self.printer.disconnect()

    def _handle_shutdown(self, signum: int, frame: Optional[object]) -> None:
        logger.info("Shutdown signal received", extra={"signal": signum})
        self._stop_event.set()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Long-running recovery service for large-format prints")
    parser.add_argument("--manifest", type=str, required=True, help="Path to the job manifest JSON file")
    parser.add_argument("--state-file", type=str, default="recovery_state.json", help="Path to save or read the print state")
    parser.add_argument("--journal-file", type=str, default="recovery_journal.json", help="Path to save or read the recovery journal")
    parser.add_argument("--heartbeat-file", type=str, default="recovery_heartbeat.json", help="Path to write heartbeat state")
    parser.add_argument("--printer-name", type=str, default=None, help="Optional printer name to use for printing")
    parser.add_argument("--log-level", type=str, default="INFO", help="Logging level")
    parser.add_argument("--log-file", type=str, default=None, help="Optional path to write logs to a file")
    return parser


def configure_logging(level: str = "INFO", log_file: Optional[str] = None) -> None:
    handler = logging.StreamHandler(sys.stdout) if log_file is None else logging.FileHandler(log_file, encoding="utf-8")
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    handler.setFormatter(formatter)
    logger = logging.getLogger()
    logger.setLevel(level.upper())
    logger.handlers = [handler]


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    configure_logging(level=args.log_level, log_file=args.log_file)

    service = RecoveryService(
        manifest_path=Path(args.manifest),
        state_file=Path(args.state_file),
        journal_file=Path(args.journal_file),
        heartbeat_file=Path(args.heartbeat_file),
        printer_name=args.printer_name,
    )
    service.start()


if __name__ == "__main__":
    main()
