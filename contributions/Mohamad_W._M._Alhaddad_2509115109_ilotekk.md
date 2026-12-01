# Individual Contribution Report

- **Name:** Mohamad W. M. Alhaddad
- **Student ID:** 2509115109
- **GitHub Username:** ilotekk
- **Role:** Project Lead, Architecture, Domain OOP, Neo4j Database Layer, Flask Backend & Security Integration

## Files & Modules Contributed
- **Project Architecture & Configuration:** `config.py`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`
- **Domain Layer (`domain/`):** `domain/__init__.py`, `domain/models.py`, `domain/rules.py`, `domain/policies.py`, `domain/alerts.py`
- **Database & Repository Layer (`database/`):** `database/__init__.py`, `database/base.py`, `database/neo4j_repo.py`, `database/memory_repo.py`, `database/seed.py`
- **Flask Web Backend & Additional Pages (`web/`):** `web/__init__.py`, `web/app.py`, `web/templates/patients.html`, `web/templates/alerts.html`, and integration updates to `web/templates/base.html` and `web/templates/dashboard.html`
- **Integration, Hardening & Tests:** `services/prescription_service.py` (ownership & input hardening updates), `cli.py` (merge conflict resolution, `--memory` auto-seeding, path-traversal & `Ctrl+C` guards, clinician-scoped alerts), `tests/test_medgaurd.py` (security, route, and edge-case tests)

## Detailed Summary of Contributions
1. **System Architecture & Skeleton:** Designed the 4-layer OOP architecture (`domain/`, `database/`, `services/`, `web/`, `cli.py`) and built the initial repository skeleton so all 5 team members could work independently in parallel.
2. **Pure OOP Domain Layer (`domain/`):**
   - Built custom exception hierarchy (`MedGaurdError`, `ValidationError`, `NotFoundError`, `AuthorizationError`, `DatabaseConnectionError`), `@dataclass` entities, encapsulated `PrescriptionRequest` with read-only `@property` validation, and `SafetyReport.__add__`.
   - Implemented `SafetyRule(ABC)` with 4 polymorphic clinical checks (`DosageRule`, `DuplicateIngredientRule`, `DrugInteractionRule`, `AllergyConditionRule`).
   - Implemented Strategy pattern decision policies (`strict_policy`, `pharmacist_override_policy`) and `AlertChannel(ABC)` (`ConsoleAlert`, `LogFileAlert` with path-traversal protection) plus duck-typed `write_safety_receipt`.
3. **Neo4j Graph Database & Repository Pattern (`database/`):**
   - Defined `PrescriptionRepository(ABC)` and implemented both `Neo4jRepository` and `InMemoryRepository`.
   - Wrote `UNIQUE` schema constraints, strictly parameterized Cypher (`$param`) multi-hop queries (`find_drug_interactions`, `find_condition_contraindications`, `find_duplicate_ingredients`, triple `NOT EXISTS` `find_safe_alternatives`), per-clinician ownership & alert scoping (`(:User)-[:MANAGES]->(:Patient)`), graph JSON queries, ACID write transactions (`session.execute_write`), and the idempotent `seed.py` loader.
4. **Flask Backend, Dedicated Pages & Security Hardening (`web/`, `cli.py`, `tests/`):**
   - Implemented the Flask app factory `create_app(repo, secret_key)`, session auth, `/medications`, `/patients`, `/alerts`, `/patients/<id>`, `/patients/<id>/prescribe`, `/api/patients/<id>/graph`, and `404`/`405`/`500` error handlers.
   - Hardened the app against open redirects, session fixation, cross-clinician alert/patient data leaks, `bool`/`NaN`/`inf`/overflow doses, CLI receipt path traversal, and invalid ports; added HTTP-only cookies and security headers.
   - Reviewed and merged teammate pull requests, resolved merge conflicts on `cli.py` and `services/auth_service.py`, expanded `tests/test_medgaurd.py`, and finalized `README.md`.

## Verification
- Verified all 14 automated tests pass via `pytest -v` (covering domain rules, pharmacist overrides, Flask routes, cross-user isolation, Cypher/XSS payloads, and CLI bad-input handling).
- Verified end-to-end seeding, clinical conflict blocking, safe alternative prescribing, and persistence against local Neo4j and the Flask Web UI.
