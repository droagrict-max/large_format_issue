import json
from pathlib import Path

import pytest

from backend.print_recovery import PrintJobManifest, PrintJobPlan, RecoveryEngine, RecoveryStrip


def test_manifest_validation_positive():
    manifest = PrintJobManifest(
        job_name="test-job",
        total_bands=10,
        band_height_mm=5.0,
        overlap_bands=1,
        recovery_margin_mm=10.0,
    )
    manifest.validate()


def test_manifest_validation_negative_total_bands():
    with pytest.raises(ValueError):
        PrintJobManifest(
            job_name="test-job",
            total_bands=0,
            band_height_mm=5.0,
            overlap_bands=1,
            recovery_margin_mm=10.0,
        ).validate()


def test_simulate_print_and_recover(tmp_path: Path):
    job = PrintJobPlan(total_bands=6, band_height_mm=5.0, overlap_bands=1)
    engine = RecoveryEngine(job, recovery_margin_mm=10.0)
    journal_path = tmp_path / "journal.json"
    state_path = tmp_path / "state.json"

    engine.attach_journal(journal_path)
    simulation = engine.simulate_print(interrupt_after_band=3)
    assert simulation["interrupted"] is True
    assert simulation["completed_bands"] == [1, 2, 3]
    assert json.loads(simulation["last_strip"])["band_id"] == 3

    engine.save_state(state_path)
    assert state_path.exists()

    recovery = engine.recover_from_last_checkpoint()
    assert recovery["resume_from_band"] == 2
    assert recovery["bands_to_reprint"] == [2, 3, 4, 5, 6]


def test_load_state_and_resume_from_journal(tmp_path: Path):
    job = PrintJobPlan(total_bands=5, band_height_mm=5.0, overlap_bands=1)
    engine = RecoveryEngine(job, recovery_margin_mm=10.0)
    journal_path = tmp_path / "journal.json"
    state_path = tmp_path / "state.json"

    engine.attach_journal(journal_path)
    engine.simulate_print(interrupt_after_band=2)
    engine.save_state(state_path)

    restored_engine = RecoveryEngine(job, recovery_margin_mm=10.0)
    restored_engine.attach_journal(journal_path)
    restored_engine.load_state(state_path)
    recovery = restored_engine.recover_from_last_checkpoint()

    assert recovery["resume_from_band"] == 1 or recovery["resume_from_band"] == 1
    assert recovery["bands_to_reprint"] == [1, 2, 3, 4, 5]
