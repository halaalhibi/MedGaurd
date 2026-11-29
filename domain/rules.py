"""Clinical safety rules for evaluating prescription requests.

Defines an abstract SafetyRule contract and four concrete rule classes
that each check one independent clinical safety condition.
"""

from abc import ABC, abstractmethod

from domain.models import Medication, PrescriptionRequest, SafetyReport


class SafetyRule(ABC):
    """Abstract base class for all prescription safety rules.

    Every concrete rule must implement evaluate() and return a SafetyReport
    containing any conflicts found.
    """

    @abstractmethod
    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Check one safety aspect of the prescription and return a SafetyReport."""
        pass


class DosageRule(SafetyRule):
    """Validates single-dose bounds and maximum total daily dosage."""

    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Flag SEVERE conflicts if dose_mg or daily_dose_mg exceeds safe limits."""
        pass


class DuplicateIngredientRule(SafetyRule):
    """Detects whether the patient already has an active medication with the same ingredient."""

    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Query the repository for overlapping active ingredients and flag conflicts."""
        pass


class DrugInteractionRule(SafetyRule):
    """Detects multi-hop drug-to-drug interactions via shared ingredient relationships."""

    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Query the repository for interactions between active meds and the requested med."""
        pass


class AllergyConditionRule(SafetyRule):
    """Detects contraindications between the requested medication's ingredients and patient conditions."""

    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Query the repository for allergy or disease contraindications and return conflicts."""
        pass
