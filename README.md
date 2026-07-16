# Large Format Recovery Engine

An internal host-side recovery workflow engine for large-format print jobs.

## What it is

This project provides a recovery engine that:
- reads a print job manifest
- simulates band-by-band print progress
- writes checkpoint state and an audit journal
- computes a recovery/resume plan after an interruption

## What it is not

- not a direct printer controller
- not dependent on third-party RIPs or hardware integrations
- not intended to be an autonomous print system

## Quick start

1. Install Python 3.10+.
2. Install the package:

```bash
python -m pip install -e .
```

3. Run the recovery workflow from the CLI:

```bash
large-format-recovery --manifest example_manifest.json --interrupt-after-band 4 --state-file recovery_state.json --journal-file recovery_journal.json
```

4. Launch the Devil/Angel UI:

```bash
large-format-recovery-ui
```

The UI provides a guided recovery experience with an Angel guidance panel and Devil warning panel, helping operators review retry and overlap decisions.

## Package entry point

The CLI entry point is `large-format-recovery`.

## Production service mode

For true always-alive production operation, run the service entry point:

```bash
large-format-recovery-service --manifest example_manifest.json --state-file recovery_state.json --journal-file recovery_journal.json --heartbeat-file recovery_heartbeat.json
```

Or use the platform launcher scripts:

- Windows: `recovery_service.bat`
- Unix: `recovery_service.sh`

Service mode keeps the engine running, refreshes heartbeat state, and resumes incomplete jobs automatically when the process restarts.

### Windows service / scheduled task

Use Task Scheduler or a service wrapper like NSSM to run `recovery_service.bat` at startup or on failure. Example Task Scheduler action:

- Program/script: `C:\Windows\System32\cmd.exe`
- Add arguments: `/c "C:\path\to\large_format_issue\recovery_service.bat"`
- Start in: `C:\path\to\large_format_issue`

### Linux / macOS systemd

Create a unit file such as:

```ini
[Unit]
Description=Large Format Recovery Service
After=network.target

[Service]
Type=simple
WorkingDirectory=/path/to/large_format_issue
ExecStart=/usr/bin/python3 -m backend.print_recovery.service --manifest /path/to/large_format_issue/example_manifest.json --state-file /path/to/large_format_issue/recovery_state.json --journal-file /path/to/large_format_issue/recovery_journal.json --heartbeat-file /path/to/large_format_issue/recovery_heartbeat.json
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable it with:

```bash
sudo systemctl enable large-format-recovery.service
sudo systemctl start large-format-recovery.service
```

## Printer integration

Real printer integration is available on Windows via the optional `printer` dependency:

```bash
python -m pip install -e .[printer]
```

Then use the CLI with printer output:

```bash
large-format-recovery --manifest example_manifest.json --print-to-printer --printer-name "My Printer" --state-file recovery_state.json --journal-file recovery_journal.json
```

If printer support is unavailable, the package falls back to a simulated printer controller.

## Deployment packaging

Build and install the package for deployment:

```bash
python -m pip install -e .
python -m build
```

Optional Windows printer support is enabled with the `[printer]` extras.

## Paths and artifacts

- `example_manifest.json` — sample job manifest
- `recovery_state.json` — state output file
- `recovery_journal.json` — recovery journal output file

## Development

- `backend/print_recovery/recovery_protocol.py` — core recovery engine, validation, persistence, journal
- `backend/print_recovery/cli.py` — CLI for executing the recovery workflow

## Testing

Run the local tests with:

```bash
python -m pytest
```
