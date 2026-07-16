from __future__ import annotations

import json
import logging
import os
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)

PathLike = Union[str, os.PathLike]


@dataclass
class PrintJobPlan:
    total_bands: int
    band_height_mm: float
    overlap_bands: int = 1

    def validate(self) -> None:
        if not isinstance(self.total_bands, int) or self.total_bands <= 0:
            raise ValueError("total_bands must be a positive integer")
        if not isinstance(self.band_height_mm, (int, float)) or self.band_height_mm <= 0:
            raise ValueError("band_height_mm must be a positive number")
        if not isinstance(self.overlap_bands, int) or self.overlap_bands < 0:
            raise ValueError("overlap_bands must be a non-negative integer")
        if self.overlap_bands >= self.total_bands:
            raise ValueError("overlap_bands must be smaller than total_bands")


@dataclass
class RecoveryStrip:
    sequence: int
    band_id: int
    checksum: int

    def to_payload(self) -> str:
        return json.dumps(
            {
                "sequence": self.sequence,
                "band_id": self.band_id,
                "checksum": self.checksum,
            }
        )

    @classmethod
    def from_payload(cls, payload: str) -> "RecoveryStrip":
        data = json.loads(payload)
        return cls(sequence=data["sequence"], band_id=data["band_id"], checksum=data["checksum"])


@dataclass
class PrintJobManifest:
    job_name: str
    total_bands: int
    band_height_mm: float
    overlap_bands: int = 1
    recovery_margin_mm: float = 10.0

    def validate(self) -> None:
        if not isinstance(self.job_name, str) or not self.job_name.strip():
            raise ValueError("job_name must be a non-empty string")
        if not isinstance(self.total_bands, int) or self.total_bands <= 0:
            raise ValueError("total_bands must be a positive integer")
        if not isinstance(self.band_height_mm, (int, float)) or self.band_height_mm <= 0:
            raise ValueError("band_height_mm must be a positive number")
        if not isinstance(self.overlap_bands, int) or self.overlap_bands < 0:
            raise ValueError("overlap_bands must be a non-negative integer")
        if self.overlap_bands >= self.total_bands:
            raise ValueError("overlap_bands must be smaller than total_bands")
        if not isinstance(self.recovery_margin_mm, (int, float)) or self.recovery_margin_mm < 0:
            raise ValueError("recovery_margin_mm must be a non-negative number")

    def save_to(self, path: PathLike) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.validate()
        with path.open("w", encoding="utf-8") as handle:
            json.dump(asdict(self), handle, indent=2)

    @classmethod
    def load_from(cls, path: PathLike) -> "PrintJobManifest":
        path_obj = Path(path)
        if not path_obj.exists():
            raise FileNotFoundError(f"Manifest not found: {path_obj}")
        with path_obj.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        manifest = cls(**data)
        manifest.validate()
        return manifest


class RecoveryJournal:
    def __init__(self, state_path: PathLike):
        self.state_path = Path(state_path)
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.entries: List[Dict[str, Any]] = []

    def add_entry(
        self,
        event: str,
        band_id: Optional[int] = None,
        strip: Optional[RecoveryStrip] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        entry: Dict[str, Any] = {
            "timestamp": self._current_timestamp(),
            "event": event,
        }
        if band_id is not None:
            entry["band_id"] = band_id
        if strip is not None:
            entry["strip"] = {
                "sequence": strip.sequence,
                "band_id": strip.band_id,
                "checksum": strip.checksum,
            }
        if details is not None:
            entry["details"] = details
        self.entries.append(entry)
        self.save()

    def save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        with self.state_path.open("w", encoding="utf-8") as handle:
            json.dump({"entries": self.entries}, handle, indent=2)

    def load(self) -> None:
        if not self.state_path.exists():
            self.entries = []
            return
        with self.state_path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        self.entries = data.get("entries", [])

    def _current_timestamp(self) -> str:
        return datetime.now(timezone.utc).isoformat()


class RecoveryEngine:
    def __init__(self, job: PrintJobPlan, recovery_margin_mm: float = 10.0):
        self.job = job
        self.recovery_margin_mm = recovery_margin_mm
        self.completed_bands: List[int] = []
        self.last_strip: Optional[RecoveryStrip] = None
        self.journal: Optional[RecoveryJournal] = None
        self.state_path: Optional[Path] = None
        self.heartbeat_path: Optional[Path] = None
        self.job.validate()

    def simulate_print(self, interrupt_after_band: int) -> Dict[str, Any]:
        if not isinstance(interrupt_after_band, int) or interrupt_after_band <= 0:
            raise ValueError("interrupt_after_band must be a positive integer")
        if interrupt_after_band > self.job.total_bands:
            raise ValueError("interrupt_after_band cannot exceed total_bands")
        self.completed_bands = []
        self.last_strip = None

        for band_id in range(1, interrupt_after_band + 1):
            self.completed_bands.append(band_id)
            self.last_strip = RecoveryStrip(
                sequence=band_id,
                band_id=band_id,
                checksum=(band_id * 17) % 255,
            )
            if self.journal is not None:
                self.journal.add_entry(
                    event="band_completed",
                    band_id=band_id,
                    strip=self.last_strip,
                    details={"checksum": self.last_strip.checksum},
                )
            if self.state_path is not None:
                self.save_state(self.state_path)
            if self.heartbeat_path is not None:
                self.write_heartbeat(event="band_checkpoint")

        interrupted = interrupt_after_band < self.job.total_bands
        if self.journal is not None:
            self.journal.add_entry(
                event="print_simulation_complete",
                details={
                    "completed_bands": list(self.completed_bands),
                    "interrupted": interrupted,
                },
            )
        if self.heartbeat_path is not None:
            self.write_heartbeat(event="simulation_complete")

        logger.info(
            "Print simulation complete",
            extra={
                "completed_bands": self.completed_bands,
                "interrupted": interrupted,
                "last_strip": self.last_strip.to_payload() if self.last_strip else None,
            },
        )
        return {
            "completed_bands": list(self.completed_bands),
            "interrupted": interrupted,
            "last_strip": self.last_strip.to_payload() if self.last_strip else None,
            "recovery_margin_mm": self.recovery_margin_mm,
        }

    def resume_print(self, printer: Any, stop_event: Optional[Any] = None) -> Dict[str, Any]:
        if self.state_path is None:
            raise ValueError("State path must be attached before resuming print.")
        if self.journal is None:
            raise ValueError("Journal must be attached before resuming print.")

        recovery = self.recover_from_last_checkpoint()
        bands_to_print = recovery["bands_to_reprint"]
        printed_bands: List[int] = []
        failed_band: Optional[int] = None

        for band_id in bands_to_print:
            if stop_event is not None and stop_event.is_set():
                break

            strip = RecoveryStrip(
                sequence=band_id,
                band_id=band_id,
                checksum=(band_id * 17) % 255,
            )
            self.last_strip = strip

            printer_result = printer.print_band(band_id, strip.to_payload())
            self.journal.add_entry(
                event="band_printed" if printer_result.success else "print_failed",
                band_id=band_id,
                strip=strip if printer_result.success else None,
                details={"message": printer_result.message, "job_id": printer_result.job_id},
            )

            if not printer_result.success:
                failed_band = band_id
                break

            if band_id not in self.completed_bands:
                self.completed_bands.append(band_id)
            self.save_state(self.state_path)
            if self.heartbeat_path is not None:
                self.write_heartbeat(event="band_printed")
            printed_bands.append(band_id)

        return {
            "success": failed_band is None,
            "printed_bands": printed_bands,
            "failed_band": failed_band,
            "recovery": recovery,
        }

    def attach_state(self, state_path: PathLike) -> None:
        self.state_path = Path(state_path)
        if self.state_path.parent:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)

    def attach_heartbeat(self, heartbeat_path: PathLike) -> None:
        self.heartbeat_path = Path(heartbeat_path)
        if self.heartbeat_path.parent:
            self.heartbeat_path.parent.mkdir(parents=True, exist_ok=True)
        self.write_heartbeat(event="heartbeat_attached")

    def _atomic_write(self, file_path: Path, data: str) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=str(file_path.parent), delete=False) as handle:
            handle.write(data)
            temp_path = Path(handle.name)
        os.replace(temp_path, file_path)

    def write_heartbeat(self, event: str = "heartbeat") -> None:
        if self.heartbeat_path is None:
            return
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "completed_bands": self.completed_bands,
            "last_strip": self.last_strip.to_payload() if self.last_strip else None,
            "job": {
                "total_bands": self.job.total_bands,
                "band_height_mm": self.job.band_height_mm,
                "overlap_bands": self.job.overlap_bands,
            },
        }
        self._atomic_write(self.heartbeat_path, json.dumps(payload, indent=2))

    def validate_integrity(self) -> None:
        if self.completed_bands and self.last_strip is None:
            raise ValueError("Completed bands exist but last strip is missing")
        if self.last_strip and self.completed_bands[-1] != self.last_strip.band_id:
            raise ValueError("Last strip band_id does not match completed bands")
        if self.completed_bands != sorted(set(self.completed_bands)):
            raise ValueError("Completed bands are not a sorted unique sequence")
        if self.journal is not None and self.completed_bands:
            band_entries = [entry for entry in self.journal.entries if entry.get("event") == "band_completed"]
            if band_entries and band_entries[-1].get("band_id") != self.completed_bands[-1]:
                raise ValueError("Journal last checkpoint does not match completed bands")

    def recover_from_last_checkpoint(self) -> Dict[str, Any]:
        if not self.completed_bands and self.journal is not None:
            self._load_completed_from_journal()

        if not self.completed_bands:
            resume_from_band = 1
        else:
            last_confirmed = self.completed_bands[-1]
            resume_from_band = max(1, last_confirmed - self.job.overlap_bands)

        bands_to_reprint = list(range(resume_from_band, self.job.total_bands + 1))
        recovery_plan = {
            "resume_from_band": resume_from_band,
            "bands_to_reprint": bands_to_reprint,
            "last_strip": self.last_strip.to_payload() if self.last_strip else None,
            "recovery_margin_mm": self.recovery_margin_mm,
            "estimated_recovery_height_mm": self.job.band_height_mm * len(bands_to_reprint),
        }

        if self.journal is not None:
            self.journal.add_entry(event="recovery_plan_generated", details=recovery_plan)

        logger.info("Recovery plan generated", extra=recovery_plan)
        return recovery_plan

    def save_state(self, state_path: PathLike) -> None:
        path = Path(state_path)
        payload = json.dumps(
            {
                "completed_bands": self.completed_bands,
                "last_strip": self.last_strip.to_payload() if self.last_strip else None,
                "job": {
                    "total_bands": self.job.total_bands,
                    "band_height_mm": self.job.band_height_mm,
                    "overlap_bands": self.job.overlap_bands,
                },
            },
            indent=2,
        )
        self._atomic_write(path, payload)

        logger.info("Print state saved", extra={"state_path": str(path)})
        if self.journal is not None:
            self.journal.add_entry(event="state_saved", details={"state_path": str(path)})

    def load_state(self, state_path: PathLike) -> None:
        path = Path(state_path)
        if not path.exists():
            logger.warning("State file does not exist", extra={"state_path": str(path)})
            return

        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        job_data = data.get("job")
        if job_data:
            self.job = PrintJobPlan(
                total_bands=job_data["total_bands"],
                band_height_mm=job_data["band_height_mm"],
                overlap_bands=job_data["overlap_bands"],
            )
            self.job.validate()

        self.completed_bands = data.get("completed_bands", [])
        self.last_strip = (
            RecoveryStrip.from_payload(data["last_strip"]) if data.get("last_strip") else None
        )
        logger.info("Print state loaded", extra={"state_path": str(path)})

    def attach_journal(self, state_path: PathLike) -> None:
        self.journal = RecoveryJournal(state_path)
        self.journal.load()
        logger.info("Journal attached", extra={"journal_path": str(self.journal.state_path)})

    def _load_completed_from_journal(self) -> None:
        if self.journal is None:
            return

        band_ids = [entry["band_id"] for entry in self.journal.entries if entry.get("event") == "band_completed"]
        self.completed_bands = sorted(set(band_ids))
        if band_ids:
            last_entry = self.journal.entries[-1]
            if "strip" in last_entry:
                strip_data = last_entry["strip"]
                self.last_strip = RecoveryStrip(
                    sequence=strip_data["sequence"],
                    band_id=strip_data["band_id"],
                    checksum=strip_data["checksum"],
                )
        logger.info("Recovered completed bands from journal", extra={"completed_bands": self.completed_bands})
