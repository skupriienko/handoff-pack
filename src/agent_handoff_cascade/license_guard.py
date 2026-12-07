"""OSS Apache-2.0 license status for agent-handoff-cascade."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LicenseStatus:
    """OSS Apache-2.0 license status."""

    enforced: bool
    authorized: bool
    tier: str
    reason: str


def check_license(license_key: str | None = None) -> LicenseStatus:
    """Return Apache-2.0 open-source authorization status."""
    _ = license_key
    return LicenseStatus(
        enforced=False,
        authorized=True,
        tier="apache-2.0-oss",
        reason="Open-source Apache-2.0 license (all features enabled).",
    )
