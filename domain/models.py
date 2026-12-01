"""Core domain models and custom exceptions for MedGaurd.

Defines all entities, value objects, encapsulated request validation,
combinable safety reports, and domain-specific exceptions.
"""

import math
from dataclasses import dataclass, field
from datetime import date


# =============================================================================
# Custom Exceptions
# =============================================================================

class MedGaurdError(Exception):
    """Base exception for all MedGaurd domain and application errors."""


class ValidationError(MedGaurdError):
    """Raised when user input breaks a business or format rule."""


class NotFoundError(MedGaurdError):
    """Raised when a requested Patient, Medication, User, or Prescription does not exist."""


class AuthorizationError(MedGaurdError):
    """Raised when a user lacks permission for an action or patient record."""


class DatabaseConnectionError(MedGaurdError):
    """Raised when Neo4j is unreachable or a database transaction fails."""


# =============================================================================
# Core Clinical & Staff Entities
# =============================================================================

@dataclass
class User:
    """Represents a logged-in clinician (DOCTOR or PHARMACIST) stored in Neo4j."""

    username: str
    full_name: str
    role: str  # "DOCTOR" or "PHARMACIST"
    password_hash: str


@dataclass
class Patient:
    """Represents a patient node in the clinical graph."""

    id: str
    name: str
    age: int
    weight_kg: float


@dataclass
class Condition:
    """Represents a patient allergy or chronic disease."""

    code: str
    name: str
    kind: str  # "allergy" or "disease"


@dataclass
class Ingredient:
    """Represents an active chemical ingredient inside a medication."""

    code: str
    name: str


@dataclass
class Medication:
    """Represents a prescribable medication with safe dosage boundaries."""

    code: str
    name: str
    therapeutic_class: str
    min_dose_mg: float
    max_dose_mg: float
    daily_max_mg: float


@dataclass
class Conflict:
    """Represents one safety issue found by a SafetyRule.

    path_nodes stores the node IDs involved so the web graph UI
    can highlight the conflict path in red.
    """

    rule_name: str
    severity: str  # "LOW", "MODERATE", or "SEVERE"
    message: str
    path_nodes: list[str] = field(default_factory=list)


@dataclass
class SafetyAlert:
    """Represents an alert record saved when a prescription is blocked or overridden."""

    id: str
    severity: str
    message: str
    created_at: str
    channel: str


# =============================================================================
# Encapsulated Input Object
# =============================================================================

class PrescriptionRequest:
    """Validated request to prescribe a medication to a patient.

    Stores core values privately and exposes read-only @property getters
    so invalid doses, frequencies, or dates cannot enter the safety engine.
    """

    def __init__(
        self,
        patient_id: str,
        med_code: str,
        dose_mg: float,
        frequency_per_day: int,
        prescribed_on: str | None = None,
    ) -> None:
        """Validate all inputs (positive dose, >=1 frequency, YYYY-MM-DD date) and store privately."""
        clean_patient = str(patient_id).strip()
        clean_med = str(med_code).strip().upper()
        if not clean_patient:
            raise ValidationError("Patient ID cannot be empty.")
        if not clean_med:
            raise ValidationError("Medication code cannot be empty.")

        if isinstance(dose_mg, bool):
            raise ValidationError("Dose must be a valid number, not a boolean.")
        try:
            numeric_dose = float(dose_mg)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Dose must be a valid number.") from exc
        if math.isnan(numeric_dose) or math.isinf(numeric_dose):
            raise ValidationError("Dose must be a real number of mg.")
        if numeric_dose <= 0 or numeric_dose > 1_000_000:
            raise ValidationError("Dose must be between 0 and 1,000,000 mg.")

        if isinstance(frequency_per_day, bool):
            raise ValidationError("Frequency per day must be a whole number.")
        try:
            numeric_freq = int(frequency_per_day)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Frequency per day must be a whole number.") from exc
        if numeric_freq < 1 or numeric_freq > 24:
            raise ValidationError("Frequency per day must be between 1 and 24.")

        if prescribed_on is None or str(prescribed_on).strip() == "":
            parsed_date = date.today()
        else:
            raw_date = str(prescribed_on).strip()
            if len(raw_date) != 10:
                raise ValidationError("Date must follow strict YYYY-MM-DD format.")
            try:
                parsed_date = date.fromisoformat(raw_date)
            except ValueError as exc:
                raise ValidationError(f"Invalid date '{raw_date}'. Use YYYY-MM-DD.") from exc

        self._patient_id = clean_patient
        self._med_code = clean_med
        self._dose_mg = numeric_dose
        self._frequency_per_day = numeric_freq
        self._prescribed_on = parsed_date

    @property
    def patient_id(self) -> str:
        """Return the target patient ID (read-only)."""
        return self._patient_id

    @property
    def med_code(self) -> str:
        """Return the target medication code (read-only)."""
        return self._med_code

    @property
    def dose_mg(self) -> float:
        """Return the validated single dose in milligrams (read-only)."""
        return self._dose_mg

    @property
    def frequency_per_day(self) -> int:
        """Return how many times per day the medication is taken (read-only)."""
        return self._frequency_per_day

    @property
    def prescribed_on(self) -> date:
        """Return the validated prescription date (read-only)."""
        return self._prescribed_on

    @property
    def daily_dose_mg(self) -> float:
        """Compute total daily intake: dose_mg * frequency_per_day."""
        return self._dose_mg * self._frequency_per_day


# =============================================================================
# Safety Report
# =============================================================================

SEVERITY_RANK = {
    "NONE": 0,
    "LOW": 1,
    "MODERATE": 2,
    "SEVERE": 3,
}


@dataclass
class SafetyReport:
    """Aggregates Conflict findings returned by one or more SafetyRule objects."""

    conflicts: list[Conflict] = field(default_factory=list)

    def __add__(self, other: "SafetyReport") -> "SafetyReport":
        """Combine two SafetyReports into a new report without mutating the originals."""
        if not isinstance(other, SafetyReport):
            return NotImplemented
        return SafetyReport(conflicts=[*self.conflicts, *other.conflicts])

    @property
    def highest_severity(self) -> str:
        """Return the worst severity present: 'NONE', 'LOW', 'MODERATE', or 'SEVERE'."""
        if not self.conflicts:
            return "NONE"
        return max(
            (c.severity for c in self.conflicts),
            key=lambda sev: SEVERITY_RANK.get(sev, 0),
        )

    @property
    def is_safe(self) -> bool:
        """Return True if there are no MODERATE or SEVERE conflicts."""
        return SEVERITY_RANK.get(self.highest_severity, 0) < SEVERITY_RANK["MODERATE"]


# =============================================================================
# Prescription Decision
# =============================================================================

@dataclass
class PrescriptionDecision:
    """Complete outcome returned by PrescriptionService to both Flask Web UI and CLI."""

    prescription_id: str
    patient_id: str
    med_code: str
    status: str  # "APPROVED", "OVERRIDDEN", "NEEDS_OVERRIDE", or "BLOCKED"
    report: SafetyReport
    alternatives: list[Medication] = field(default_factory=list)
    alert: SafetyAlert | None = None
    next_step: str = ""
