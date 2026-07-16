# Executive Summary

## What this system is

This repository implements an internal large-format print recovery engine with:
- manifest-driven recovery planning
- checkpoint state persistence
- a recovery journal audit trail
- structured JSON logging for operational review
- a Devil/Angel operator UI for guided decisions

## What it delivers

- reliable resume plan calculation after an interruption
- overlap-aware recovery to avoid repeat printing or skipped bands
- file-based state and journal storage for deterministic restarts
- CLI and UI execution paths for operators

## Key assets

- `backend/print_recovery/recovery_protocol.py` — core engine, validation, persistence, recovery plan
- `backend/print_recovery/cli.py` — structured CLI workflow
- `backend/print_recovery/ui.py` — Devil/Angel operator UI
- `README.md` — project overview and usage
- `tests/test_recovery_engine.py` — validation of interruption and recovery behavior

## Current readiness

- Package installs with `python -m pip install -e .`
- CLI entry point: `large-format-recovery`
- UI entry point: `large-format-recovery-ui`
- Test suite passes: `4 passed`

## What remains before broad adoption

- formal validation/evaluation artifacts
- additional operator and deployment documentation
- formal error and failure handling policy
- security/compliance review for government release
- production packaging and release process

## Recommended talking points

1. "This is now an internal recovery engine, not a research prototype."
2. "The system tracks state, writes an audit journal, and computes resume plans safely."
3. "We have both CLI and guided UI for operators."
4. "Remaining work is QA, evaluation, and deployment packaging — not core recovery logic."
