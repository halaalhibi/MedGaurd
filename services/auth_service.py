"""Clinician authentication and account management service.

Provides password hashing, login verification, and user lookup backed by
any PrescriptionRepository implementation.
"""

from werkzeug.security import check_password_hash, generate_password_hash

from database.base import PrescriptionRepository
from domain.models import AuthorizationError, User, ValidationError


class AuthService:
    """Manages Doctor and Pharmacist authentication and registration."""

    ALLOWED_ROLES = ("DOCTOR", "PHARMACIST")
    MIN_PASSWORD_LEN = 8

    def __init__(self, repo: PrescriptionRepository) -> None:
        """Bind the service to a PrescriptionRepository."""
        self._repo = repo

    def authenticate(self, username: str, password: str) -> User:
        """Verify credentials and return the authenticated User, or raise AuthorizationError."""
        user = self._repo.get_user(self._clean(username))
        # Same error for unknown user / wrong password (no user enumeration)
        if user is None or not check_password_hash(user.password_hash, password or ""):
            raise AuthorizationError("Invalid username or password.")
        return user

    def register_user(
        self,
        username: str,
        full_name: str,
        role: str,
        password: str,
    ) -> User:
        """Validate inputs, hash the password, and persist a new clinician account."""
        username = self._clean(username)
        full_name = (full_name or "").strip()
        role = (role or "").strip().upper()

        if not username:
            raise ValidationError("Username is required.")
        if not full_name:
            raise ValidationError("Full name is required.")
        if role not in self.ALLOWED_ROLES:
            raise ValidationError(f"Role must be one of: {', '.join(self.ALLOWED_ROLES)}.")
        if not password or len(password) < self.MIN_PASSWORD_LEN:
            raise ValidationError(
                f"Password must be at least {self.MIN_PASSWORD_LEN} characters."
            )
        if self._repo.get_user(username) is not None:
            raise ValidationError("Username already exists.")

        user = User(
            username=username,
            full_name=full_name,
            role=role,
            password_hash=generate_password_hash(password),
        )
        self._repo.create_user(user)
        return user

    def require_user(self, username: str) -> User:
        """Fetch an existing clinician by username or raise AuthorizationError."""
        user = self._repo.get_user(self._clean(username))
        if user is None:
            raise AuthorizationError("User not found.")
        return user

    @staticmethod
    def _clean(username: str) -> str:
        return (username or "").strip().lower()
