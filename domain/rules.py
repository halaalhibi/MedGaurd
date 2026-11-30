"""Clinical safety rules for evaluating prescription requests.

Defines an abstract SafetyRule contract and four concrete rule classes
that each check one independent clinical safety condition.
"""

from abc import ABC, abstractmethod

from domain.models import Conflict, Medication, PrescriptionRequest, SafetyReport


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


class DosageRule(SafetyRule):
    """Validates single-dose bounds and maximum total daily dosage."""

    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Flag conflicts if dose_mg or daily_dose_mg falls outside safe limits."""
        conflicts: list[Conflict] = []

        if request.dose_mg < medication.min_dose_mg:
            conflicts.append(
                Conflict(
                    rule_name="DosageRule",
                    severity="MODERATE",
                    message=(
                        f"Single dose {request.dose_mg:g} mg for {medication.name} is below "
                        f"minimum therapeutic dose ({medication.min_dose_mg:g} mg)."
                    ),
                    path_nodes=[request.patient_id, f"MED:{medication.code}"],
                )
            )
        elif request.dose_mg > medication.max_dose_mg:
            conflicts.append(
                Conflict(
                    rule_name="DosageRule",
                    severity="SEVERE",
                    message=(
                        f"Single dose {request.dose_mg:g} mg for {medication.name} exceeds "
                        f"maximum single dose ({medication.max_dose_mg:g} mg)."
                    ),
                    path_nodes=[request.patient_id, f"MED:{medication.code}"],
                )
            )

        if request.daily_dose_mg > medication.daily_max_mg:
            conflicts.append(
                Conflict(
                    rule_name="DosageRule",
                    severity="SEVERE",
                    message=(
                        f"Total daily dose {request.daily_dose_mg:g} mg for {medication.name} "
                        f"exceeds maximum daily limit ({medication.daily_max_mg:g} mg/day)."
                    ),
                    path_nodes=[request.patient_id, f"MED:{medication.code}"],
                )
            )

        return SafetyReport(conflicts=conflicts)


class DuplicateIngredientRule(SafetyRule):
    """Detects whether the patient already has an active medication with the same ingredient."""

    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Query the repository for overlapping active ingredients and flag conflicts."""
        conflicts = repo.find_duplicate_ingredients(request.patient_id, medication.code)
        return SafetyReport(conflicts=conflicts)


class DrugInteractionRule(SafetyRule):
    """Detects multi-hop drug-to-drug interactions via shared ingredient relationships."""

    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Query the repository for interactions between active meds and the requested med."""
        conflicts = repo.find_drug_interactions(request.patient_id, medication.code)
        return SafetyReport(conflicts=conflicts)


class AllergyConditionRule(SafetyRule):
    """Detects contraindications between the requested medication's ingredients and patient conditions."""

    def evaluate(
        self,
        request: PrescriptionRequest,
        medication: Medication,
        repo,
    ) -> SafetyReport:
        """Query the repository for allergy or disease contraindications and return conflicts."""
        conflicts = repo.find_condition_contraindications(request.patient_id, medication.code)
        return SafetyReport(conflicts=conflicts)
