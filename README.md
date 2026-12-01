# MedGaurd — Safe Prescription Checker

MedGaurd is a clinical prescription safety application built with **OOP Python**, **Neo4j**, **Flask**, and a companion **`argparse` CLI**.

> **Disclaimer:** MedGaurd is an educational software engineering prototype and is not intended for real medical guidance.

## Why Neo4j?
Clinical prescription safety depends on multi-hop relationship traversals:
- `Patient → Prescription → Medication → Ingredient ↔ Ingredient ← Medication` (drug-to-drug interactions)
- `Patient → Condition ← Ingredient ← Medication` (allergies and disease contraindications)
- Searching conflict-free replacement medications within the same therapeutic class (`NOT EXISTS` subqueries)
- Per-clinician patient & alert ownership (`User -[:MANAGES]-> Patient -[:HAS_PRESCRIPTION]-> Prescription -[:TRIGGERED_ALERT]-> SafetyAlert`)

Modeling these links natively in Neo4j stores each interaction rule once (zero duplication), avoids multi-table SQL joins, and powers the live interactive clinical graph in the web UI.

## Core Business Logic & Security
- **Per-Clinician Isolation:** Every Doctor or Pharmacist can only view, prescribe for, and see alerts for their own managed patients (`AuthorizationError` / HTTP `403` otherwise).
- **Input & Dosage Guardrails:** `PrescriptionRequest` validates positive real doses (rejecting `NaN`, `inf`, booleans, negative/zero values), valid daily frequencies (`1–24`), and strict `YYYY-MM-DD` dates.
- **Polymorphic Safety Engine:** Runs 4 `SafetyRule(ABC)` checks (`DosageRule`, `DuplicateIngredientRule`, `DrugInteractionRule`, `AllergyConditionRule`) and combines findings via `SafetyReport.__add__`.
- **Role-Based Policy Strategy:** `SEVERE` conflicts are always `BLOCKED`; `MODERATE` conflicts require `NEEDS_OVERRIDE` in `strict` mode and can only be `OVERRIDDEN` by a `PHARMACIST` supplying a clinical reason.
- **Safe Alternatives & Atomic Persistence:** Blocked or held prescriptions automatically recommend conflict-free medications in the same therapeutic class, persist the prescription and `SafetyAlert` in one ACID Neo4j transaction, and dispatch alerts via `AlertChannel(ABC)`.
- **Hardened Against Malicious Input:** Parameterized Cypher (`$param`), hashed passwords (`werkzeug.security`), HTTP-only cookies, security headers, path-traversal guards on log/receipt files, and clean error handling (zero raw Python tracebacks).

## Project Structure
- `domain/` — Pure OOP Python models, exceptions, safety rules, decision policies, and alert channels
  - `domain/__init__.py` — Domain package marker
  - `domain/models.py` — Entities, encapsulated `PrescriptionRequest`, `SafetyReport` (`__add__`), `PrescriptionDecision`, custom exceptions
  - `domain/rules.py` — `SafetyRule(ABC)` and concrete clinical checks (`DosageRule`, `DuplicateIngredientRule`, `DrugInteractionRule`, `AllergyConditionRule`)
  - `domain/policies.py` — Strategy policies (`strict_policy`, `pharmacist_override_policy`)
  - `domain/alerts.py` — `AlertChannel(ABC)` (`ConsoleAlert`, `LogFileAlert`) and duck-typed `write_safety_receipt`
- `database/` — Persistence layer
  - `database/__init__.py` — Database package marker
  - `database/base.py` — `PrescriptionRepository(ABC)` interface
  - `database/neo4j_repo.py` — Neo4j implementation with `UNIQUE` constraints, parameterized Cypher, and ACID transactions
  - `database/memory_repo.py` — In-memory repository for offline runs and automated tests
  - `database/seed.py` — Idempotent starter data loader (staff accounts, clinical catalog, sample patients)
- `services/` — Application orchestration shared by both Flask and CLI
  - `services/__init__.py` — Services package marker
  - `services/auth_service.py` — Clinician authentication, registration, and role lookup (`DOCTOR` / `PHARMACIST`)
  - `services/prescription_service.py` — End-to-end safety evaluation, ownership enforcement, safe alternative lookup, transactional persistence, and alerts
  - `services/formatter.py` — `@singledispatch` and `@overload` display formatters
- `web/` — Flask Web UI
  - `web/__init__.py` — Web package marker
  - `web/app.py` — Flask routes (`login`, `register`, `logout`, `dashboard`, `patients`, `medications`, `alerts`, `patient_detail`, `prescribe`, JSON graph API, error handlers)
  - `web/templates/` — Jinja2 HTML templates (`base.html`, `_components.html`, `login.html`, `dashboard.html`, `patients.html`, `medications.html`, `alerts.html`, `patient.html`, `error.html`)
  - `web/static/` — Stylesheet (`style.css`), interactive graph script (`graph.js`), and offline bundled assets (`vendor/vis-network.min.js`, `fonts/`)
- `cli.py` — Argument-parsed CLI (`seed`, `patient`, `prescribe`, `alerts`, `serve`)
- `config.py` — Environment configuration loader (`.env`)
- `tests/test_medgaurd.py` — Automated `pytest` unit, Flask, CLI, and security test suite
- `contributions/` — Individual team member contribution reports
- `requirements.txt` — Python package dependencies
- `.env.example` — Template for Neo4j and Flask environment variables
- `.gitignore` — Excludes local `.env`, virtual environments, caches, and runtime log files

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your local Neo4j credentials (bolt://localhost:7687)
```

## Starter Accounts (Loaded by `seed`)
| Username | Password | Role | Sample Managed Patients |
|---|---|---|---|
| `dr_sara` | `doctor123` | `DOCTOR` | `P1` (Ali Kaya — Warfarin + Penicillin Allergy), `P2` (Elif Can — Stomach Ulcer) |
| `pharm_ali` | `pharma123` | `PHARMACIST` | `P3` (Zeynep Demir — Lisinopril), `P4` (Mehmet Yilmaz — Metformin + Asthma) |

New clinician accounts can also be created on the `/register` page in the Web UI.

## CLI Usage
```bash
# 1. Initialize Neo4j UNIQUE constraints and load starter data
python cli.py seed

# 2. Inspect a patient managed by a clinician
python cli.py patient P1 --user dr_sara

# 3. Evaluate a prescription (strict mode — Ibuprofen clashes with Warfarin -> BLOCKED + Paracetamol suggested)
python cli.py prescribe --user dr_sara --patient P1 --med IBUPROFEN --dose 400 --freq 2

# 4. Pharmacist override for a MODERATE interaction (with required reason)
python cli.py prescribe --user pharm_ali --patient P3 --med IBUPROFEN --dose 400 --freq 1 --policy override --override-reason "Short course with monitoring"

# 5. View recent safety alerts (optionally scoped to one clinician)
python cli.py alerts --limit 10 --user dr_sara

# 6. Launch the Flask Web UI (http://127.0.0.1:5000)
python cli.py serve --port 5000

# Offline in-memory mode (auto-seeds without a running Neo4j server):
python cli.py --memory serve --port 5000
```

## Running Tests
```bash
pytest -v
```
