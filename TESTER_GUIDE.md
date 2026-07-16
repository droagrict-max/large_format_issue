# Tester Guide

## Purpose
This tool is an internal recovery workflow engine for large-format print jobs. It is designed for controlled deployment and operator review. It is not a fully autonomous printer controller.

## What it does
- Reads a job manifest
- Simulates band-by-band progress
- Writes a recovery journal
- Calculates a resume plan after interruption

## What it does not do
- It does not directly control the printer
- It does not require firmware changes
- It does not guarantee recovery for every printer setup

## How to run
From the project root:

```bash
python -m backend.print_recovery.simple_ui example_manifest.json 4 /tmp/print-recovery-state.json /tmp/print-recovery-journal.json
```

## What to test
- power interruption simulation
- Windows crash simulation
- RIP crash simulation
- operator stop
- partial journal state

## What to report
Please report:
- which printer/RIP setup you used
- whether the resume plan made sense
- whether the workflow was clear
- any confusing or unexpected behavior
