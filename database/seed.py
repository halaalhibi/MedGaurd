"""Idempotent starter data loader for MedGaurd.

Populates staff accounts, the clinical medication/interaction catalog, and
sample patients through the PrescriptionRepository interface so seeding works
identically on Neo4j and the in-memory store.
"""

from werkzeug.security import generate_password_hash

from database.base import PrescriptionRepository
from domain.models import (
    Condition,
    Ingredient,
    Medication,
    Patient,
    PrescriptionRequest,
    User,
)


def seed_users(repo: PrescriptionRepository) -> int:
    """Create starter Doctor and Pharmacist accounts with hashed passwords."""
    pass


def seed_clinical_catalog(repo: PrescriptionRepository) -> dict:
    """Populate conditions, active ingredients, medications, and safety interaction links."""
    pass


def seed_sample_patients(repo: PrescriptionRepository) -> int:
    """Create sample patients with baseline conditions and active prescriptions."""
    pass


def seed_database(repo: PrescriptionRepository) -> dict:
    """Initialize schema constraints and load all starter data idempotently."""
    pass
