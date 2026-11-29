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
    pass
