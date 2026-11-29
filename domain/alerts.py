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
        pass

    @abstractmethod
    def send(self, alert: SafetyAlert) -> str:
        """Deliver the alert through this channel and return a delivery acknowledgment."""
        pass


class ConsoleAlert(AlertChannel):
    """Prints formatted safety alerts to standard output."""

    def send(self, alert: SafetyAlert) -> str:
        """Print the formatted alert to the terminal and return an acknowledgment string."""
        pass


class LogFileAlert(AlertChannel):
    """Appends formatted safety alerts to a validated log file path."""

    def __init__(self, log_path: Path, allowed_dir: Path) -> None:
        """Validate that log_path stays inside allowed_dir to prevent path traversal."""
        pass

    def send(self, alert: SafetyAlert) -> str:
        """Append the formatted alert to the log file and return an acknowledgment string."""
        pass


def write_safety_receipt(stream, decision: PrescriptionDecision) -> None:
    """Write a human-readable prescription safety receipt to any text stream.

    Accepts any file-like object implementing write(str), such as an open file
    or io.StringIO.
    """
    pass
