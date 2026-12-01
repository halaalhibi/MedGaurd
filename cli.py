"""Command-line interface for MedGaurd.

Provides argument-parsed commands for seeding data, inspecting patients,
evaluating prescriptions, viewing safety alerts, and launching the Flask Web UI.
"""

import argparse
import sys
from pathlib import Path

from config import AppConfig, load_config
from database.base import PrescriptionRepository
from database.memory_repo import InMemoryRepository
from database.neo4j_repo import Neo4jRepository
from database.seed import seed_database
from domain.alerts import ConsoleAlert, LogFileAlert, write_safety_receipt
from domain.models import MedGaurdError, PrescriptionRequest
from services.auth_service import AuthService
from services.formatter import format_display
from services.prescription_service import PrescriptionService
from web.app import create_app


def build_parser() -> argparse.ArgumentParser:
    """Build and return the top-level argparse CLI parser with all subcommands."""
    parser = argparse.ArgumentParser(prog="medgaurd", description="MedGaurd prescription safety CLI")
    parser.add_argument(
        "--memory",
        action="store_true",
        help="Use the in-memory store (auto-seeded) instead of Neo4j.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("seed", help="Create constraints and load starter data.")

    p_patient = sub.add_parser("patient", help="Show a patient's profile and history.")
    p_patient.add_argument("patient_id")
    p_patient.add_argument("--username", required=True, help="Clinician username.")

    p_rx = sub.add_parser("prescribe", help="Evaluate and save a prescription.")
    p_rx.add_argument("--username", required=True, help="Clinician username.")
    p_rx.add_argument("--patient", required=True, dest="patient_id")
    p_rx.add_argument("--med", required=True, dest="med_code")
    p_rx.add_argument("--dose", required=True, help="Single dose in mg.")
    p_rx.add_argument("--freq", required=True, help="Times per day.")
    p_rx.add_argument("--date", default=None, help="YYYY-MM-DD (default: today).")
    p_rx.add_argument("--policy", default="strict", help="Decision policy name.")
    p_rx.add_argument("--reason", default="", help="Override reason (pharmacist).")
    p_rx.add_argument("--receipt", default=None, help="Write a safety receipt to this file.")

    p_alerts = sub.add_parser("alerts", help="Show recent safety alerts.")
    p_alerts.add_argument("--limit", type=int, default=20)

    p_serve = sub.add_parser("serve", help="Run the Flask web UI.")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=5000)
    p_serve.add_argument("--debug", action="store_true")

    return parser


def build_repository(use_memory: bool, config: AppConfig) -> PrescriptionRepository:
    """Instantiate either InMemoryRepository or Neo4jRepository based on flags and config."""
    if use_memory or config.storage_backend == "memory":
        return InMemoryRepository()
    # ASSUMED constructor signature of Neo4jRepository
    return Neo4jRepository(
        config.neo4j_uri,
        config.neo4j_user,
        config.neo4j_password,
        config.neo4j_database,
    )


def handle_seed(repo: PrescriptionRepository) -> int:
    """Initialize database constraints and load starter clinical and user data."""
    summary = seed_database(repo)
    print("Seed complete:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    return 0


def handle_patient(service: PrescriptionService, args: argparse.Namespace) -> int:
    """Display a patient's profile, conditions, and active prescriptions."""
    # main() resolves args.username into args.user before calling this handler
    overview = service.get_patient_overview(args.patient_id, args.user)
    patient = overview["patient"]
    print(f"Patient {patient.id}: {patient.name} | {patient.age} years | {patient.weight_kg} kg")

    print("\nConditions:")
    if overview["conditions"]:
        for cond in overview["conditions"]:
            print(f"  - {cond.name} ({cond.kind})")
    else:
        print("  None")

    print("\nPrescriptions:")
    if overview["prescriptions"]:
        for rx in overview["prescriptions"]:
            print("  - " + ", ".join(f"{k}={v}" for k, v in rx.items()))
    else:
        print("  None")
    return 0


def handle_prescribe(
    auth_service: AuthService,
    rx_service: PrescriptionService,
    args: argparse.Namespace,
) -> int:
    """Evaluate and persist a prescription, print the decision, and optionally write a receipt."""
    user = auth_service.require_user(args.username)
    request = PrescriptionRequest(
        patient_id=args.patient_id,
        med_code=args.med_code,
        dose_mg=args.dose,
        frequency_per_day=args.freq,
        prescribed_on=args.date,
    )
    decision = rx_service.prescribe(
        request,
        user,
        policy_name=args.policy,
        override_reason=args.reason,
    )
    print(format_display(decision))

    if args.receipt:
        with open(args.receipt, "w", encoding="utf-8") as handle:
            write_safety_receipt(handle, decision)
        print(f"\nReceipt written to {args.receipt}")
    return 0


def handle_alerts(repo: PrescriptionRepository, args: argparse.Namespace) -> int:
    """Print the most recent safety alerts stored in the repository."""
    alerts = repo.list_alerts(args.limit)
    if not alerts:
        print("No alerts found.")
        return 0
    formatter = ConsoleAlert()
    for alert in alerts:
        print(formatter.format_message(alert))
    return 0


def handle_serve(
    repo: PrescriptionRepository,
    config: AppConfig,
    args: argparse.Namespace,
) -> int:
    """Start the Flask web server bound to the configured repository."""
    app = create_app(repo, config)  # ASSUMED signature of create_app
    app.run(host=args.host, port=args.port, debug=args.debug)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments, dispatch to the selected handler, and handle errors cleanly."""
    args = build_parser().parse_args(argv)
    config = load_config()
    repo = None
    try:
        repo = build_repository(args.memory, config)

        # In-memory data vanishes between runs, so load starter data automatically.
        if args.command != "seed" and isinstance(repo, InMemoryRepository):
            seed_database(repo)

        auth_service = AuthService(repo)
        channels = [
            ConsoleAlert(),
            LogFileAlert(Path(config.alert_log_path), Path.cwd()),
        ]
        rx_service = PrescriptionService(repo, alert_channels=channels)

        if args.command == "seed":
            return handle_seed(repo)
        if args.command == "patient":
            args.user = auth_service.require_user(args.username)
            return handle_patient(rx_service, args)
        if args.command == "prescribe":
            return handle_prescribe(auth_service, rx_service, args)
        if args.command == "alerts":
            return handle_alerts(repo, args)
        if args.command == "serve":
            return handle_serve(repo, config, args)
        return 1
    except MedGaurdError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    finally:
        if repo is not None: 
            repo.close()


if __name__ == "__main__":
    sys.exit(main())
