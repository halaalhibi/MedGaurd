"""Display formatting utilities for CLI and web reporting.

Uses singledispatch to format dates and clinical domain objects uniformly,
and typed overloads for dosage formatting.
"""

import math
from datetime import date
from functools import singledispatch
from typing import overload

from domain.models import Conflict, PrescriptionDecision, SafetyReport, ValidationError


@singledispatch
def format_display(value) -> str:
    """Default fallback formatter converting any unhandled value to a string."""
    if value is None:
        return "-"
    return str(value)


@format_display.register(date)
def _format_date(value: date) -> str:
    """Format a date object as DD/MM/YYYY for user-facing reports."""
    return value.strftime("%d/%m/%Y")


@format_display.register(Conflict)
def _format_conflict(value: Conflict) -> str:
    """Format a single Conflict as '[SEVERITY] RuleName: message'."""
    return f"[{value.severity}] {value.rule_name}: {value.message}"


@format_display.register(SafetyReport)
def _format_safety_report(value: SafetyReport) -> str:
    """Format all conflicts in a SafetyReport, or report that no conflicts exist."""
    if not value.conflicts:
        return "No conflicts found."
    lines = [f"Highest severity: {value.highest_severity}"]
    for number, conflict in enumerate(value.conflicts, start=1):
        lines.append(f"  {number}. {format_display(conflict)}")
    return "\n".join(lines)


@format_display.register(PrescriptionDecision)
def _format_decision(value: PrescriptionDecision) -> str:
    """Format a complete PrescriptionDecision including status, conflicts, alternatives, and next step."""
    lines = [
        f"Decision: {value.status}",
        f"Prescription: {value.prescription_id}",
        f"Patient: {value.patient_id}",
        f"Medication: {value.med_code}",
        "Safety check:",
    ]
    for line in format_display(value.report).splitlines():
        lines.append(f"  {line}")

    if value.alternatives:
        names = ", ".join(f"{med.name} ({med.code})" for med in value.alternatives)
        lines.append(f"Safer alternatives: {names}")

    if value.next_step:
        lines.append(f"Next step: {value.next_step}")
    return "\n".join(lines)


@overload
def normalize_dose_label(value: float) -> str: ...


@overload
def normalize_dose_label(value: int) -> str: ...


@overload
def normalize_dose_label(value: str) -> str: ...


def normalize_dose_label(value):
    """Return a clean dosage label string (e.g., '400 mg') from numeric or text input."""
    # bool is a subclass of int, so reject it explicitly (True must not become "1 mg").
    if isinstance(value, bool):
        raise ValidationError("Dose must be a number, not True/False.")

    if isinstance(value, str):
        text = value.strip().lower()
        if text.endswith("mg"):
            text = text[:-2].strip()
        try:
            number = float(text)
        except ValueError:
            raise ValidationError(f"Invalid dose: {value!r}. Use a number like 400 or '400 mg'.") from None
    elif isinstance(value, (int, float)):
        number = float(value)
    else:
        raise ValidationError(f"Unsupported dose type: {type(value).__name__}.")

    if math.isnan(number) or math.isinf(number) or number <= 0:
        raise ValidationError("Dose must be a positive number.")

    # 400.0 -> "400", 2.50 -> "2.5"
    label = f"{number:.2f}".rstrip("0").rstrip(".")
    return f"{label} mg"
