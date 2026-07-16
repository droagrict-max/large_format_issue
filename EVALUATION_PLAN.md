# Evaluation Plan

## Goal

Validate the recovery engine for accurate resume planning, audit visibility, and safe restart behavior.

## Evaluation categories

### 1. Functional correctness
- confirm valid manifests are accepted
- confirm invalid manifests are rejected with clear errors
- confirm interruption simulation produces the expected completed band list
- confirm recovery plan resumes from the correct overlap band
- confirm resume plan never skips a printed band

### 2. Persistence and recovery
- confirm state file is returned after simulation
- confirm journal contains ordered entries with timestamps
- confirm engine can restore from state and journal after restart
- confirm invalid or missing state/journal files are handled gracefully

### 3. UX / operator flow
- confirm UI launches successfully
- confirm manifest, state, and journal paths can be selected
- confirm output and guidance panels populate after run
- confirm the UI clearly flags interrupted vs completed runs

### 4. Operational readiness
- document installation steps
- document CLI and UI run commands
- validate on the target Windows environment
- produce an executive summary for stakeholders

## Deliverables

- `README.md` with usage and package entry points
- `EXECUTIVE_SUMMARY.md` for executive briefing
- `tests/test_recovery_engine.py` with interruption/recovery checks
- `recovery_state.json` and `recovery_journal.json` examples produced from a run
- `EVALUATION_PLAN.md` to track remaining test scope
