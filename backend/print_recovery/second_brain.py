from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from .recovery_protocol import PrintJobManifest, RecoveryEngine


@dataclass
class AdviceEntry:
    priority: str
    title: str
    message: str
    action: str


class SecondBrain:
    def __init__(self, manifest: PrintJobManifest, engine: RecoveryEngine | None = None):
        self.manifest = manifest
        self.engine = engine

    def analyze_manifest(self) -> List[Dict[str, str]]:
        advice: List[AdviceEntry] = []

        if self.manifest.overlap_bands <= 0:
            advice.append(
                AdviceEntry(
                    priority="high",
                    title="Overlap is minimal",
                    message="Overlap bands are zero or missing. Recovery must not assume any safe reprint overlap.",
                    action="Increase overlap_bands to at least 1 for safer resume behavior.",
                )
            )

        if self.manifest.recovery_margin_mm <= 0:
            advice.append(
                AdviceEntry(
                    priority="high",
                    title="Recovery margin is zero",
                    message="No recovery margin is configured, which increases the risk of incomplete prints after resume.",
                    action="Set recovery_margin_mm to a positive value based on media and printer tolerance.",
                )
            )

        if self.manifest.total_bands < 2:
            advice.append(
                AdviceEntry(
                    priority="medium",
                    title="Very small job",
                    message="This job is small, so recovery is easier, but you still need proper state tracking.",
                    action="Confirm that state and journal writing are enabled for every band.",
                )
            )

        if not advice:
            advice.append(
                AdviceEntry(
                    priority="low",
                    title="Manifest looks healthy",
                    message="The manifest configuration is valid and ready for the recovery engine.",
                    action="Proceed with the workflow and monitor the audit trail.",
                )
            )

        return [entry.__dict__ for entry in advice]

    def analyze_recovery(self, simulation: Dict[str, Any], recovery: Dict[str, Any]) -> List[Dict[str, str]]:
        advice: List[AdviceEntry] = []
        completed = simulation.get("completed_bands", [])
        interrupted = simulation.get("interrupted", False)
        resume_from = recovery.get("resume_from_band")

        if not completed:
            advice.append(
                AdviceEntry(
                    priority="critical",
                    title="No progress recorded",
                    message="No bands were completed before interruption. Full restart may be required.",
                    action="Validate the manifest and state file, then re-run from band 1 if needed.",
                )
            )
            return [entry.__dict__ for entry in advice]

        if interrupted:
            advice.append(
                AdviceEntry(
                    priority="high",
                    title="Interrupted before completion",
                    message=f"Last confirmed band was {completed[-1]}. Resume plan starts at band {resume_from}.",
                    action="Do not skip the resume band and preserve the journal integrity before restart.",
                )
            )
        else:
            advice.append(
                AdviceEntry(
                    priority="medium",
                    title="Job completed",
                    message="The job completed without interruption.",
                    action="Archive the state and journal for audit and verification.",
                )
            )

        if resume_from and resume_from < completed[-1]:
            advice.append(
                AdviceEntry(
                    priority="high",
                    title="Recovery overlap applied",
                    message="Recovery starts before the last completed band to preserve alignment and avoid gaps.",
                    action="Confirm the printer uses the same origin and overlap settings on resume.",
                )
            )

        if recovery.get("estimated_recovery_height_mm", 0) > 0:
            advice.append(
                AdviceEntry(
                    priority="low",
                    title="Recovery estimate available",
                    message=f"Estimated recovery height is {recovery['estimated_recovery_height_mm']} mm.",
                    action="Use this estimate to confirm media availability and print time.",
                )
            )

        return [entry.__dict__ for entry in advice]

    def analyze_engine(self) -> List[Dict[str, str]]:
        advice: List[AdviceEntry] = []
        if self.engine is None:
            return [
                AdviceEntry(
                    priority="low",
                    title="Engine unavailable",
                    message="No engine instance is attached to the second brain.",
                    action="Attach the running engine to get live diagnostics.",
                ).__dict__
            ]

        try:
            self.engine.validate_integrity()
            advice.append(
                AdviceEntry(
                    priority="low",
                    title="Engine integrity verified",
                    message="The current engine state is consistent and valid.",
                    action="Continue monitoring and persisting state.",
                )
            )
        except Exception as exc:
            advice.append(
                AdviceEntry(
                    priority="critical",
                    title="Engine integrity failure",
                    message=str(exc),
                    action="Investigate the state/journal and correct the inconsistency before resuming.",
                )
            )

        return [entry.__dict__ for entry in advice]

    def inspect(self, simulation: Dict[str, Any], recovery: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "manifest_advice": self.analyze_manifest(),
            "recovery_advice": self.analyze_recovery(simulation, recovery),
            "engine_advice": self.analyze_engine(),
        }
