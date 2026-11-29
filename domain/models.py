"""Core domain models and custom exceptions for MedGaurd.

Defines all entities, value objects, encapsulated request validation,
combinable safety reports, and domain-specific exceptions.
"""

from dataclasses import dataclass, field
from datetime import date


# =============================================================================
# Custom Exceptions
# =============================================================================
# Used instead of raw Python errors so CLI and Flask can catch MedGaurdError
# and display clean, user-friendly messages with zero Python tracebacks.

class MedGaurdError(Exception):
    """Base exception for all MedGaurd domain and application errors."""


class ValidationError(MedGaurdError):
    """Raised when user input breaks a business or format rule (e.g., negative dose, bad date)."""


class NotFoundError(MedGaurdError):
    """Raised when a requested Patient, Medication, User, or Prescription does not exist."""


class AuthorizationError(MedGaurdError):
    """Raised when a user lacks permission for an action (e.g., DOCTOR trying to override)."""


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
    """Represents a patient allergy or chronic disease (e.g., Penicillin allergy, Ulcer)."""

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
    therapeutic_class: str  # e.g., "Painkiller", "Antibiotic" (used for safe alternatives)
    min_dose_mg: float
    max_dose_mg: float
    daily_max_mg: float


@dataclass
class Conflict:
    """Represents one safety issue found by a SafetyRule.

    path_nodes stores the Neo4j node IDs involved so the Flask graph UI
    can highlight the exact danger path in red.
    """

    rule_name: str
    severity: str  # "LOW", "MODERATE", or "SEVERE"
    message: str
    path_nodes: list[str] = field(default_factory=list)


@dataclass
class SafetyAlert:
    """Represents an alert record saved to Neo4j when a prescription is blocked or overridden."""

    id: str
    severity: str
    message: str
    created_at: str  # ISO timestamp string
    channel: str


# =============================================================================
# Encapsulated Input Object
# =============================================================================

class PrescriptionRequest:
    """Validated request to prescribe a medication to a patient.

    Uses encapsulation (_dose_mg, _frequency_per_day, _prescribed_on) and
    read-only @property getters so invalid dosage or date values can never
    enter the safety engine or database.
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
        pass

    @property
    def patient_id(self) -> str:
        """Return the target patient ID (read-only)."""
        pass

    @property
    def med_code(self) -> str:
        """Return the target medication code (read-only)."""
        pass

    @property
    def dose_mg(self) -> float:
        """Return the validated single dose in milligrams (read-only)."""
        pass

    @property
    def frequency_per_day(self) -> int:
        """Return how many times per day the medication is taken (read-only)."""
        pass

    @property
    def prescribed_on(self) -> date:
        """Return the validated prescription date (read-only)."""
        pass

    @property
    def daily_dose_mg(self) -> float:
        """Compute total daily intake: dose_mg * frequency_per_day."""
        pass


# =============================================================================
# Safety Report
# =============================================================================

@dataclass
class SafetyReport:
    """Aggregates Conflict findings returned by one or more SafetyRule objects."""

    conflicts: list[Conflict] = field(default_factory=list)

    def __add__(self, other: "SafetyReport") -> "SafetyReport":
        """Combine two SafetyReports into a new report without mutating the originals."""
        pass

    @property
    def highest_severity(self) -> str:
        """Return the worst severity present: 'NONE', 'LOW', 'MODERATE', or 'SEVERE'."""
        pass

    @property
    def is_safe(self) -> bool:
        """Return True if there are no MODERATE or SEVERE conflicts."""
        pass


# =============================================================================
# Prescription Decision
# =============================================================================

@dataclass
class PrescriptionDecision:
    """Complete outcome returned by RxService to both Flask Web UI and CLI."""

    prescription_id: str
    patient_id: str
    med_code: str
    status: str  # "APPROVED", "OVERRIDDEN", "NEEDS_OVERRIDE", or "BLOCKED"
    report: SafetyReport
    alternatives: list[Medication] = field(default_factory=list)
    alert: SafetyAlert | None = None
    next_step: str = ""
