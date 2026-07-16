from __future__ import annotations

import logging
import platform
import sys
from dataclasses import dataclass
from typing import Optional, Protocol

try:
    import win32print
except ImportError:  # pragma: no cover
    win32print = None

logger = logging.getLogger(__name__)


@dataclass
class PrinterResult:
    success: bool
    message: str
    job_id: Optional[int] = None


class PrinterConnectionError(Exception):
    pass


class PrinterInterface(Protocol):
    def connect(self) -> None:
        ...

    def print_band(self, band_id: int, payload: str) -> PrinterResult:
        ...

    def check_status(self) -> PrinterResult:
        ...

    def disconnect(self) -> None:
        ...


class WindowsPrinterController:
    def __init__(self, printer_name: Optional[str] = None) -> None:
        if win32print is None:
            raise PrinterConnectionError(
                "pywin32 is required for Windows printer integration. Install with: pip install .[printer]"
            )
        self.printer_name = printer_name or win32print.GetDefaultPrinter()
        self.printer_handle = None

    def connect(self) -> None:
        if self.printer_name is None:
            raise PrinterConnectionError("Printer name is required for Windows printer integration.")
        self.printer_handle = win32print.OpenPrinter(self.printer_name)
        logger.info("Connected to Windows printer", extra={"printer_name": self.printer_name})

    def print_band(self, band_id: int, payload: str) -> PrinterResult:
        if self.printer_handle is None:
            raise PrinterConnectionError("Printer is not connected.")

        raw_data = payload.encode("utf-8")
        try:
            job_id = win32print.StartDocPrinter(self.printer_handle, 1, ("LargeFormatRecovery", None, "RAW"))
            win32print.StartPagePrinter(self.printer_handle)
            win32print.WritePrinter(self.printer_handle, raw_data)
            win32print.EndPagePrinter(self.printer_handle)
            win32print.EndDocPrinter(self.printer_handle)
            logger.info("Printed band to Windows printer", extra={"band_id": band_id, "job_id": job_id})
            return PrinterResult(True, "Band published to printer spooler.", job_id=job_id)
        except Exception as exc:
            logger.error("Printer band send failed", exc_info=exc, extra={"band_id": band_id})
            return PrinterResult(False, f"Windows printer error: {exc}", None)

    def check_status(self) -> PrinterResult:
        if self.printer_handle is None:
            return PrinterResult(False, "Printer is not connected.")
        try:
            info = win32print.GetPrinter(self.printer_handle, 2)
            status = info.get("Status", 0)
            return PrinterResult(True, f"Printer status: {status}")
        except Exception as exc:
            return PrinterResult(False, f"Printer status failed: {exc}")

    def disconnect(self) -> None:
        if self.printer_handle is not None:
            win32print.ClosePrinter(self.printer_handle)
            self.printer_handle = None
            logger.info("Disconnected Windows printer", extra={"printer_name": self.printer_name})


class SimulatedPrinterController:
    def __init__(self, printer_name: Optional[str] = None) -> None:
        self.printer_name = printer_name or "simulated"
        self.connected = False

    def connect(self) -> None:
        self.connected = True
        logger.info("Simulated printer connected", extra={"printer_name": self.printer_name})

    def print_band(self, band_id: int, payload: str) -> PrinterResult:
        if not self.connected:
            return PrinterResult(False, "Simulated printer is not connected.")
        logger.info("Simulated printing band", extra={"band_id": band_id, "printer": self.printer_name})
        return PrinterResult(True, f"Simulated band {band_id} printed.", job_id=band_id)

    def check_status(self) -> PrinterResult:
        return PrinterResult(True, "Simulated printer is available.")

    def disconnect(self) -> None:
        self.connected = False
        logger.info("Simulated printer disconnected", extra={"printer_name": self.printer_name})


def get_printer_controller(printer_name: Optional[str] = None) -> PrinterInterface:
    if platform.system() == "Windows" and win32print is not None:
        return WindowsPrinterController(printer_name)
    return SimulatedPrinterController(printer_name)


def main() -> None:
    raise RuntimeError("This module is not intended to be executed directly. Use the recovery service entry point instead.")
