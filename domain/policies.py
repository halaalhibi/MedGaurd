"""Decision policy strategies for evaluating prescription safety reports.

Maps a SafetyReport, the requesting User, and an optional override reason
to a final prescription status without coupling decision rules to PrescriptionService.
"""

from domain.models import AuthorizationError, SafetyReport, User, ValidationError


def strict_policy(
    report: SafetyReport,
    user: User,
    override_reason: str = "",
) -> str:
    """Apply strict clinical rules.

    Returns 'BLOCKED' for SEVERE conflicts, 'NEEDS_OVERRIDE' for MODERATE
    conflicts, and 'APPROVED' when no moderate or severe conflicts exist.
    """
    severity = report.highest_severity
    if severity == "SEVERE":
        return "BLOCKED"
    if severity == "MODERATE":
        return "NEEDS_OVERRIDE"
    return "APPROVED"


def pharmacist_override_policy(
    report: SafetyReport,
    user: User,
    override_reason: str = "",
) -> str:
    """Allow authorized pharmacists to override MODERATE conflicts with a reason.

    SEVERE conflicts remain strictly blocked. Raises AuthorizationError if
    the user is not a PHARMACIST, or ValidationError if override_reason is empty.
    """
    severity = report.highest_severity
    if severity == "SEVERE":
        return "BLOCKED"
    if severity == "MODERATE":
        if user.role != "PHARMACIST":
            raise AuthorizationError(
                f"User '{user.username}' ({user.role}) cannot override MODERATE warnings. "
                "Only a PHARMACIST may use the override policy."
            )
        if not override_reason.strip():
            raise ValidationError(
                "A non-empty clinical reason is required to override a MODERATE conflict."
            )
        return "OVERRIDDEN"
    return "APPROVED"


POLICIES = {
    "strict": strict_policy,
    "override": pharmacist_override_policy,
}


def get_policy(name: str):
    """Look up a decision policy function by name or raise ValidationError."""
    key = str(name).strip().lower()
    if key not in POLICIES:
        valid = ", ".join(sorted(POLICIES))
        raise ValidationError(f"Unknown policy '{name}'. Valid options: {valid}.")
    return POLICIES[key]
