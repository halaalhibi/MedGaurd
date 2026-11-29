"""Clinician authentication and account management service.

Provides password hashing, login verification, and user lookup backed by
any PrescriptionRepository implementation.
"""

from werkzeug.security import check_password_hash, generate_password_hash

from database.base import PrescriptionRepository
from domain.models import AuthorizationError, User, ValidationError


class AuthService:
    """Manages Doctor and Pharmacist authentication and registration."""

    def __init__(self, repo: PrescriptionRepository) -> None:
        """Bind the service to a PrescriptionRepository."""
        pass

    def authenticate(self, username: str, password: str) -> User:
        """Verify credentials and return the authenticated User, or raise AuthorizationError."""
        pass

    def register_user(
        self,
        username: str,
        full_name: str,
        role: str,
        password: str,
    ) -> User:
        """Validate inputs, hash the password, and persist a new clinician account."""
        pass

    def require_user(self, username: str) -> User:
        """Fetch an existing clinician by username or raise AuthorizationError."""
        pass
