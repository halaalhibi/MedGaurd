# MedGaurd — Safe Prescription Checker

MedGaurd is a clinical prescription safety application built with **OOP Python**, **Neo4j**, **Flask**, and a companion **`argparse` CLI**.

> **Disclaimer:** MedGaurd is an educational software engineering prototype and is not intended for real medical guidance.

## Why Neo4j?
Clinical prescription safety depends on multi-hop relationship traversals:
- `Patient → Prescription → Medication → Ingredient ↔ Ingredient ← Medication` (drug-to-drug interactions)
- `Patient → Condition ← Ingredient ← Medication` (allergies and disease contraindications)
- Searching conflict-free replacement medications within the same therapeutic class

Modeling these links natively in Neo4j avoids deeply nested SQL join tables and enables live graph visualization in the web UI.

## Project Structure
- `domain/` — Pure OOP Python models, exceptions, safety rules, decision policies, and alert channels
  - `domain/models.py` — Entities, encapsulated `PrescriptionRequest`, `SafetyReport`, `PrescriptionDecision`, custom exceptions
  - `domain/rules.py` — `SafetyRule(ABC)` and concrete clinical checks (`DosageRule`, `DuplicateIngredientRule`, `DrugInteractionRule`, `AllergyConditionRule`)
  - `domain/policies.py` — Strategy policies (`strict_policy`, `pharmacist_override_policy`)
  - `domain/alerts.py` — `AlertChannel(ABC)` (`ConsoleAlert`, `LogFileAlert`) and `write_safety_receipt`
- `database/` — Persistence layer
  - `database/base.py` — `PrescriptionRepository(ABC)` interface
  - `database/neo4j_repo.py` — Neo4j implementation with `UNIQUE` constraints, parameterized Cypher, and ACID transactions
  - `database/memory_repo.py` — In-memory repository for fast offline tests
  - `database/seed.py` — Idempotent starter data loader (staff accounts, clinical catalog, sample patients)
- `services/` — Application orchestration shared by both Flask and CLI
  - `services/auth_service.py` — Clinician authentication and role lookup (`DOCTOR` / `PHARMACIST`)
  - `services/prescription_service.py` — End-to-end safety evaluation, safe alternative lookup, transactional persistence, and alerts
  - `services/formatter.py` — `@singledispatch` and `@overload` display formatters
- `web/` — Flask Web UI
  - `web/app.py` — Flask routes (login, register, dashboard, patients, medications, alerts, patient chart, prescribe, JSON graph API, error handlers)
  - `web/templates/` — Jinja2 HTML templates (`base.html`, `_components.html`, `login.html`, `dashboard.html`, `patients.html`, `medications.html`, `alerts.html`, `patient.html`, `error.html`)
  - `web/static/` — Stylesheet (`style.css`), interactive graph script (`graph.js`), and offline bundled assets (`vendor/vis-network.min.js`, `fonts/`)
- `cli.py` — Argument-parsed CLI (`seed`, `patient`, `prescribe`, `alerts`, `serve`)
- `config.py` — Environment configuration loader (`.env`)
- `tests/test_medgaurd.py` — Automated `pytest` test suite
- `contributions/` — Individual team member contribution reports

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your local Neo4j credentials
```

## CLI Usage
```bash
python cli.py seed
python cli.py patient P1 --user dr_sara
python cli.py prescribe --user dr_sara --patient P1 --med IBUPROFEN --dose 400 --freq 2
python cli.py alerts --limit 10
python cli.py serve --port 5000

# Offline in-memory mode (auto-seeds without Neo4j):
python cli.py --memory serve --port 5000
```

## Running Tests
```bash
pytest -v
```
