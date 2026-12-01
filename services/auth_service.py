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
        self._repo = repo

    def authenticate(self, username: str, password: str) -> User:
        """Verify credentials and return the authenticated User, or raise AuthorizationError."""
        clean_username = (username or "").strip()
        user = self._repo.get_user(clean_username)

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
        """Create a new clinician account."""
        username = username.strip()
        full_name = full_name.strip()
        role = role.strip().upper()

        if username == "" or full_name == "":
            raise ValidationError("Username and full name are required.")

        if role not in ("DOCTOR", "PHARMACIST"):
            raise ValidationError("Role must be DOCTOR or PHARMACIST.")

        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters.")

        if self._repo.get_user(username) is not None:
            raise ValidationError("That username is already taken.")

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
        username = username.strip()
        user = self._repo.get_user(username)

        if user is None:
           raise AuthorizationError("User not found.")

        return user
