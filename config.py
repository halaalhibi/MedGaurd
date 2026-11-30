"""Application configuration loader for MedGaurd.

Reads Neo4j connection settings, Flask session secrets, and storage options
from environment variables (with optional .env file support).
"""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass
class AppConfig:
    """Immutable runtime settings for MedGaurd."""

    neo4j_uri: str
    neo4j_user: str
    neo4j_password: str
    neo4j_database: str
    flask_secret_key: str
    storage_backend: str
    alert_log_path: str


def load_config() -> AppConfig:
    """Load environment variables from .env (if present) and return an AppConfig."""
    load_dotenv()
    backend = os.getenv("STORAGE_BACKEND", "neo4j").strip().lower()
    if backend not in ("neo4j", "memory"):
        backend = "neo4j"

    return AppConfig(
        neo4j_uri=os.getenv("NEO4J_URI", "bolt://localhost:7687").strip(),
        neo4j_user=os.getenv("NEO4J_USER", "neo4j").strip(),
        neo4j_password=os.getenv("NEO4J_PASSWORD", "neo4j").strip(),
        neo4j_database=os.getenv("NEO4J_DATABASE", "neo4j").strip(),
        flask_secret_key=os.getenv("FLASK_SECRET_KEY", "medgaurd-dev-secret").strip(),
        storage_backend=backend,
        alert_log_path=os.getenv("ALERT_LOG_PATH", "medgaurd_alerts.log").strip(),
    )
