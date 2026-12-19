"""Application roles and permission declarations."""

from enum import StrEnum


class Role(StrEnum):
    DEVELOPER = "developer"
    CEO = "ceo"


ROLE_PERMISSIONS: dict[Role, frozenset[str]] = {
    Role.DEVELOPER: frozenset({"system.admin", "leads.read", "leads.write"}),
    Role.CEO: frozenset({"leads.read", "customers.read", "analytics.read"}),
}

