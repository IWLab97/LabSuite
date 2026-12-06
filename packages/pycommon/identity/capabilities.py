"""Role-based capabilities for suite workflow actions."""

from __future__ import annotations

from collections.abc import Iterable

from pycommon.identity.models import SuiteRole

_SUBMIT_ROLES = frozenset(SuiteRole)
_REVIEW_ROLES = frozenset(
    {
        SuiteRole.SUPERUSER,
        SuiteRole.RESPONSABILE_QUALITA,
        SuiteRole.RESPONSABILE_TECNICO,
    }
)
_OBSOLETE_ROLES = frozenset(
    {SuiteRole.SUPERUSER, SuiteRole.RESPONSABILE_QUALITA}
)
_MANAGE_USERS_ROLES = frozenset({SuiteRole.SUPERUSER})


def _has_any(roles: Iterable[SuiteRole], allowed: frozenset[SuiteRole]) -> bool:
    return any(role in allowed for role in roles)


def can_submit(roles: Iterable[SuiteRole]) -> bool:
    return _has_any(roles, _SUBMIT_ROLES)


def can_reject(roles: Iterable[SuiteRole]) -> bool:
    return _has_any(roles, _REVIEW_ROLES)


def can_approve(roles: Iterable[SuiteRole]) -> bool:
    return _has_any(roles, _REVIEW_ROLES)


def can_obsolete(roles: Iterable[SuiteRole]) -> bool:
    return _has_any(roles, _OBSOLETE_ROLES)


def can_manage_users(roles: Iterable[SuiteRole]) -> bool:
    return _has_any(roles, _MANAGE_USERS_ROLES)
