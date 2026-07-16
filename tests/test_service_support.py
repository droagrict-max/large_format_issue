import json
from pathlib import Path

from backend.print_recovery.printer_integration import get_printer_controller
from backend.print_recovery.service import build_parser


def test_service_build_parser():
    parser = build_parser()
    args = parser.parse_args(["--manifest", "example_manifest.json"])

    assert args.manifest == "example_manifest.json"
    assert args.state_file == "recovery_state.json"
    assert args.journal_file == "recovery_journal.json"
    assert args.heartbeat_file == "recovery_heartbeat.json"


def test_simulated_printer_controller():
    printer = get_printer_controller()
    printer.connect()
    result = printer.print_band(1, json.dumps({"band_id": 1}))
    assert result.success is True
    assert result.job_id == 1
    printer.disconnect()
