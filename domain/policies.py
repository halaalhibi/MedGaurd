"""Decision policy strategies for evaluating prescription safety reports.

Maps a SafetyReport, the requesting User, and an optional override reason
to a final prescription status without coupling decision rules to RxService.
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
    pass


def pharmacist_override_policy(
    report: SafetyReport,
    user: User,
    override_reason: str = "",
) -> str:
    """Allow authorized pharmacists to override MODERATE conflicts with a reason.

    SEVERE conflicts remain strictly blocked. Raises AuthorizationError if
    the user is not a PHARMACIST, or ValidationError if override_reason is empty.
    """
    pass


POLICIES = {
    "strict": strict_policy,
    "override": pharmacist_override_policy,
}


def get_policy(name: str):
    """Look up a decision policy function by name or raise ValidationError."""
    pass
