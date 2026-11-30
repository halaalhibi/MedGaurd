"""Alert dispatch channels and receipt formatting utilities.

Defines an abstract AlertChannel interface with interchangeable concrete
implementations and a stream-based receipt writer.
"""

from abc import ABC, abstractmethod
from pathlib import Path

from domain.models import PrescriptionDecision, SafetyAlert, ValidationError


class AlertChannel(ABC):
    """Abstract base class for safety alert delivery channels."""

    def format_message(self, alert: SafetyAlert) -> str:
        """Build a standardized text line containing severity, timestamp, and message."""
        return f"[{alert.severity}] {alert.created_at} ({alert.id}): {alert.message}"

    @abstractmethod
    def send(self, alert: SafetyAlert) -> str:
        """Deliver the alert through this channel and return a delivery acknowledgment."""


class ConsoleAlert(AlertChannel):
    """Prints formatted safety alerts to standard output."""

    def send(self, alert: SafetyAlert) -> str:
        """Print the formatted alert to the terminal and return an acknowledgment string."""
        line = "ALERT " + self.format_message(alert)
        print(line)
        return line


class LogFileAlert(AlertChannel):
    """Appends formatted safety alerts to a validated log file path."""

    def __init__(self, log_path: Path, allowed_dir: Path) -> None:
        """Validate that log_path stays inside allowed_dir to prevent path traversal."""
        resolved_base = allowed_dir.resolve()
        resolved_target = (
            log_path.resolve() if log_path.is_absolute() else (resolved_base / log_path).resolve()
        )
        try:
            resolved_target.relative_to(resolved_base)
        except ValueError as exc:
            raise ValidationError(
                f"Alert log path '{log_path}' must stay inside '{resolved_base}'."
            ) from exc
        self._log_path = resolved_target

    def send(self, alert: SafetyAlert) -> str:
        """Append the formatted alert to the log file and return an acknowledgment string."""
        line = self.format_message(alert)
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        with self._log_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
        return f"LOGGED:{self._log_path.name}"


def write_safety_receipt(stream, decision: PrescriptionDecision) -> None:
    """Write a human-readable prescription safety receipt to any text stream.

    Accepts any file-like object implementing write(str), such as an open file
    or io.StringIO.
    """
    stream.write("=== MedGaurd Prescription Safety Receipt ===\n")
    stream.write(f"Prescription ID : {decision.prescription_id}\n")
    stream.write(f"Patient ID      : {decision.patient_id}\n")
    stream.write(f"Medication      : {decision.med_code}\n")
    stream.write(f"Decision Status : {decision.status}\n")
    stream.write(f"Highest Severity: {decision.report.highest_severity}\n")

    if decision.report.conflicts:
        stream.write("\nDetected Conflicts:\n")
        for conflict in decision.report.conflicts:
            stream.write(f"  - [{conflict.severity}] {conflict.rule_name}: {conflict.message}\n")
    else:
        stream.write("\nDetected Conflicts: None\n")

    if decision.alternatives:
        alt_names = ", ".join(f"{m.name} ({m.code})" for m in decision.alternatives)
        stream.write(f"\nSafe Alternatives: {alt_names}\n")

    if decision.next_step:
        stream.write(f"Next Step       : {decision.next_step}\n")
