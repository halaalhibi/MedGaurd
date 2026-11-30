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
    starter_users = [
        ("dr_sara", "Dr. Sara Kaya", "DOCTOR", "doctor123"),
        ("pharm_ali", "Pharm. Ali Demir", "PHARMACIST", "pharma123"),
    ]
    created = 0
    for username, full_name, role, raw_password in starter_users:
        if repo.get_user(username) is None:
            repo.create_user(
                User(
                    username=username,
                    full_name=full_name,
                    role=role,
                    password_hash=generate_password_hash(raw_password),
                )
            )
            created += 1
    return created


def seed_clinical_catalog(repo: PrescriptionRepository) -> dict:
    """Populate conditions, active ingredients, medications, and safety interaction links."""
    conditions = [
        Condition("PENICILLIN_ALLERGY", "Penicillin Allergy", "allergy"),
        Condition("NSAID_ALLERGY", "NSAID Allergy", "allergy"),
        Condition("STOMACH_ULCER", "Stomach Ulcer", "disease"),
        Condition("ASTHMA", "Asthma", "disease"),
    ]
    for cond in conditions:
        repo.upsert_condition(cond)

    ingredients = [
        Ingredient("WARFARIN", "Warfarin"),
        Ingredient("IBUPROFEN", "Ibuprofen"),
        Ingredient("ACETAMINOPHEN", "Acetaminophen"),
        Ingredient("ASPIRIN", "Aspirin"),
        Ingredient("AMOXICILLIN", "Amoxicillin"),
        Ingredient("AZITHROMYCIN", "Azithromycin"),
        Ingredient("LISINOPRIL", "Lisinopril"),
        Ingredient("AMLODIPINE", "Amlodipine"),
        Ingredient("METFORMIN", "Metformin"),
        Ingredient("OMEPRAZOLE", "Omeprazole"),
    ]
    for ing in ingredients:
        repo.upsert_ingredient(ing)

    medications = [
        (Medication("WARFARIN", "Warfarin", "Anticoagulant", 1, 10, 10), ["WARFARIN"]),
        (Medication("IBUPROFEN", "Ibuprofen", "Painkiller", 200, 800, 2400), ["IBUPROFEN"]),
        (Medication("PARACETAMOL", "Paracetamol", "Painkiller", 500, 1000, 4000), ["ACETAMINOPHEN"]),
        (Medication("ASPIRIN", "Aspirin", "Painkiller", 75, 650, 3000), ["ASPIRIN"]),
        (Medication("AMOXICILLIN", "Amoxicillin", "Antibiotic", 250, 1000, 3000), ["AMOXICILLIN"]),
        (Medication("AZITHROMYCIN", "Azithromycin", "Antibiotic", 250, 500, 500), ["AZITHROMYCIN"]),
        (Medication("LISINOPRIL", "Lisinopril", "Blood Pressure", 5, 40, 40), ["LISINOPRIL"]),
        (Medication("AMLODIPINE", "Amlodipine", "Blood Pressure", 2.5, 10, 10), ["AMLODIPINE"]),
        (Medication("METFORMIN", "Metformin", "Diabetes", 500, 1000, 2500), ["METFORMIN"]),
        (Medication("OMEPRAZOLE", "Omeprazole", "Acid Reflux", 20, 40, 40), ["OMEPRAZOLE"]),
    ]
    for med, ing_codes in medications:
        repo.upsert_medication(med, ing_codes)

    interactions = [
        ("WARFARIN", "IBUPROFEN", "SEVERE", "High risk of severe internal bleeding."),
        ("WARFARIN", "ASPIRIN", "SEVERE", "Additive anticoagulant bleeding risk."),
        ("LISINOPRIL", "IBUPROFEN", "MODERATE", "May reduce blood-pressure control and strain kidneys."),
        ("WARFARIN", "OMEPRAZOLE", "MODERATE", "May increase anticoagulant effect; INR monitoring required."),
    ]
    for ing_a, ing_b, severity, reason in interactions:
        repo.add_interaction(ing_a, ing_b, severity, reason)

    contraindications = [
        ("AMOXICILLIN", "PENICILLIN_ALLERGY", "SEVERE", "Life-threatening penicillin anaphylaxis risk."),
        ("IBUPROFEN", "NSAID_ALLERGY", "SEVERE", "Severe NSAID hypersensitivity reaction."),
        ("ASPIRIN", "STOMACH_ULCER", "SEVERE", "High risk of gastrointestinal bleeding."),
        ("IBUPROFEN", "STOMACH_ULCER", "SEVERE", "NSAID aggravates gastric ulcer bleeding."),
    ]
    for ing_code, cond_code, severity, reason in contraindications:
        repo.add_contraindication(ing_code, cond_code, severity, reason)

    return {
        "conditions": len(conditions),
        "ingredients": len(ingredients),
        "medications": len(medications),
        "interactions": len(interactions),
        "contraindications": len(contraindications),
    }


def seed_sample_patients(repo: PrescriptionRepository) -> int:
    """Create sample patients with baseline conditions and active prescriptions."""
    patients = [
        (Patient("P1", "Ali Kaya", 54, 78.0), ["PENICILLIN_ALLERGY"], "dr_sara"),
        (Patient("P2", "Elif Can", 31, 62.0), ["STOMACH_ULCER"], "dr_sara"),
        (Patient("P3", "Zeynep Demir", 61, 70.0), [], "pharm_ali"),
        (Patient("P4", "Mehmet Yilmaz", 42, 84.0), ["ASTHMA"], "pharm_ali"),
    ]
    for patient, cond_codes, owner in patients:
        repo.add_patient(patient, cond_codes, owner)

    baseline_rxs = [
        ("RX-SEED-P1", PrescriptionRequest("P1", "WARFARIN", 5, 1, "2026-11-28"), "dr_sara"),
        ("RX-SEED-P3", PrescriptionRequest("P3", "LISINOPRIL", 10, 1, "2026-11-27"), "pharm_ali"),
        ("RX-SEED-P4", PrescriptionRequest("P4", "METFORMIN", 500, 2, "2026-11-26"), "pharm_ali"),
    ]
    for rx_id, req, issuer in baseline_rxs:
        existing_ids = {r["id"] for r in repo.get_patient_prescriptions(req.patient_id)}
        if rx_id not in existing_ids:
            repo.save_prescription_transaction(
                prescription_id=rx_id,
                request=req,
                username=issuer,
                status="APPROVED",
                override_reason="",
                alert=None,
            )

    return len(patients)


def seed_database(repo: PrescriptionRepository) -> dict:
    """Initialize schema constraints and load all starter data idempotently."""
    repo.init_schema()
    users_created = seed_users(repo)
    catalog = seed_clinical_catalog(repo)
    patients_count = seed_sample_patients(repo)
    return {
        "users_created": users_created,
        "patients": patients_count,
        **catalog,
    }
