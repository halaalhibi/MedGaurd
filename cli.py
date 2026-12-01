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
from domain.models import MedGaurdError, PrescriptionRequest, ValidationError
from services.auth_service import AuthService
from services.formatter import format_display
from services.prescription_service import PrescriptionService
from web.app import create_app


def build_parser():
    """Set up the commands and options the CLI accepts."""
    parser = argparse.ArgumentParser(description="MedGaurd")
    parser.add_argument("--memory", action="store_true")

    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("seed")

    patient = commands.add_parser("patient")
    patient.add_argument("patient_id")
    patient.add_argument("--user", default="dr_sara")

    prescribe = commands.add_parser("prescribe")
    prescribe.add_argument("--user", required=True)
    prescribe.add_argument("--patient", required=True)
    prescribe.add_argument("--med", required=True)
    prescribe.add_argument("--dose", required=True, type=float)
    prescribe.add_argument("--freq", type=int, default=1)
    prescribe.add_argument("--date", dest="prescribed_on")
    prescribe.add_argument("--policy", default="strict")
    prescribe.add_argument("--override-reason", default="")
    prescribe.add_argument("--receipt")

    alerts = commands.add_parser("alerts")
    alerts.add_argument("--limit", type=int, default=10)
    alerts.add_argument("--user", default=None)

    serve = commands.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=5000)
    serve.add_argument("--debug", action="store_true")

    return parser


def build_repository(use_memory: bool, config: AppConfig):
    """Choose the memory database or Neo4j."""
    if use_memory or config.storage_backend == "memory":
        return InMemoryRepository()

    return Neo4jRepository(
        config.neo4j_uri,
        config.neo4j_user,
        config.neo4j_password,
        config.neo4j_database,
    )


def handle_seed(repo: PrescriptionRepository) -> int:
    """Add the sample users, patients, and medication data."""
    results = seed_database(repo)

    print("Sample data is ready:")
    for name, number in results.items():
        print(f"{name.replace('_', ' ').title()}: {number}")

    return 0


def handle_patient(
    auth_service: AuthService,
    rx_service: PrescriptionService,
    args: argparse.Namespace,
) -> int:
    """Show a patient's details and prescriptions."""
    user = auth_service.require_user(args.user)
    info = rx_service.get_patient_overview(args.patient_id, user)
    patient = info["patient"]

    print(f"{patient.name} ({patient.id})")
    print(f"Age: {patient.age}")
    print(f"Weight: {patient.weight_kg} kg")

    print("\nConditions:")
    if info["conditions"]:
        for condition in info["conditions"]:
            print(f"- {condition.name}")
    else:
        print("- None")

    print("\nPrescriptions:")
    if info["prescriptions"]:
        for item in info["prescriptions"]:
            print(f"- {item['med_name']}: {item['status']}")
    else:
        print("- None")

    return 0


def handle_prescribe(
    auth_service: AuthService,
    rx_service: PrescriptionService,
    args: argparse.Namespace,
) -> int:
    """Check a prescription and show the result."""
    user = auth_service.require_user(args.user)

    request = PrescriptionRequest(
        patient_id=args.patient,
        med_code=args.med,
        dose_mg=args.dose,
        frequency_per_day=args.freq,
        prescribed_on=args.prescribed_on,
    )

    result = rx_service.prescribe(
        request,
        user,
        policy_name=args.policy,
        override_reason=args.override_reason,
    )

    print(format_display(result))

    if args.receipt:
        base_dir = Path.cwd().resolve()
        target = Path(args.receipt)
        resolved = target.resolve() if target.is_absolute() else (base_dir / target).resolve()
        try:
            resolved.relative_to(base_dir)
        except ValueError as exc:
            raise ValidationError(
                f"Receipt path '{args.receipt}' must stay inside '{base_dir}'."
            ) from exc
        if resolved.is_dir():
            raise ValidationError(f"Receipt path '{args.receipt}' is a directory, not a file.")
        resolved.parent.mkdir(parents=True, exist_ok=True)
        with resolved.open("w", encoding="utf-8") as file:
            write_safety_receipt(file, result)
        print(f"\nReceipt saved to {resolved}")

    return 0


def handle_alerts(
    auth_service: AuthService,
    repo: PrescriptionRepository,
    args: argparse.Namespace,
) -> int:
    """Show recent safety alerts, optionally filtered to one clinician's patients."""
    if args.limit <= 0:
        raise ValidationError("The alert limit must be a positive integer.")

    owner_username = None
    if args.user:
        owner_username = auth_service.require_user(args.user).username

    alerts = repo.list_alerts(limit=args.limit, owner_username=owner_username)

    if not alerts:
        print("There are no alerts.")
        return 0

    for alert in alerts:
        print(f"[{alert.severity}] {alert.message}")

    return 0


def handle_serve(
    repo: PrescriptionRepository,
    config: AppConfig,
    args: argparse.Namespace,
) -> int:
    """Start the web app."""
    if not 1 <= args.port <= 65535:
        raise ValidationError("Port must be between 1 and 65535.")
    app = create_app(repo, config.flask_secret_key)
    app.run(host=args.host, port=args.port, debug=args.debug)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the command and show a helpful message if something goes wrong."""
    parser = build_parser()
    args = parser.parse_args(argv)
    config = load_config()
    repo = None

    try:
        repo = build_repository(args.memory, config)
        if args.command != "seed" and isinstance(repo, InMemoryRepository):
            seed_database(repo)
        auth_service = AuthService(repo)
        rx_service = PrescriptionService(
            repo,
            alert_channels=[
                ConsoleAlert(),
                LogFileAlert(Path(config.alert_log_path), Path.cwd()),
            ],
        )

        if args.command == "seed":
            return handle_seed(repo)

        if args.command == "patient":
            return handle_patient(auth_service, rx_service, args)

        if args.command == "prescribe":
            return handle_prescribe(auth_service, rx_service, args)

        if args.command == "alerts":
            return handle_alerts(auth_service, repo, args)

        if args.command == "serve":
            return handle_serve(repo, config, args)

        return 0

    except (MedGaurdError, ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    except KeyboardInterrupt:
        print("\nCancelled by user.", file=sys.stderr)
        return 130

    finally:
        if repo is not None:
            repo.close()


if __name__ == "__main__":
    sys.exit(main())
