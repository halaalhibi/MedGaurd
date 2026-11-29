"""Display formatting utilities for CLI and web reporting.

Uses singledispatch to format dates and clinical domain objects uniformly,
and typed overloads for dosage formatting.
"""

from datetime import date
from functools import singledispatch
from typing import overload

from domain.models import Conflict, PrescriptionDecision, SafetyReport


@singledispatch
def format_display(value) -> str:
    """Default fallback formatter converting any unhandled value to a string."""
    pass


@format_display.register(date)
def _format_date(value: date) -> str:
    """Format a date object as DD/MM/YYYY for user-facing reports."""
    pass


@format_display.register(Conflict)
def _format_conflict(value: Conflict) -> str:
    """Format a single Conflict as '[SEVERITY] RuleName: message'."""
    pass


@format_display.register(SafetyReport)
def _format_safety_report(value: SafetyReport) -> str:
    """Format all conflicts in a SafetyReport, or report that no conflicts exist."""
    pass


@format_display.register(PrescriptionDecision)
def _format_decision(value: PrescriptionDecision) -> str:
    """Format a complete PrescriptionDecision including status, conflicts, alternatives, and next step."""
    pass


@overload
def normalize_dose_label(value: float) -> str: ...


@overload
def normalize_dose_label(value: int) -> str: ...


@overload
def normalize_dose_label(value: str) -> str: ...


def normalize_dose_label(value):
    """Return a clean dosage label string (e.g., '400 mg') from numeric or text input."""
    pass
