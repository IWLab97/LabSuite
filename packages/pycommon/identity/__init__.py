"""Local suite identity: users, roles, session, capabilities."""

from pycommon.identity.capabilities import (
    can_approve,
    can_manage_users,
    can_obsolete,
    can_reject,
    can_submit,
)
from pycommon.identity.models import SuiteRole, User
from pycommon.identity.passwords import hash_password, verify_password
from pycommon.identity.session import (
    ENV_ROLES,
    ENV_USER,
    IdentitySession,
    apply_session_to_environ,
    clear_session,
    current_roles,
    current_username,
    load_session,
    session_active,
    write_session,
)
from pycommon.identity.store import IdentityStore, SCHEMA_VERSION, init_identity_db

__all__ = [
    "ENV_ROLES",
    "ENV_USER",
    "SCHEMA_VERSION",
    "IdentitySession",
    "IdentityStore",
    "SuiteRole",
    "User",
    "apply_session_to_environ",
    "can_approve",
    "can_manage_users",
    "can_obsolete",
    "can_reject",
    "can_submit",
    "clear_session",
    "current_roles",
    "current_username",
    "hash_password",
    "init_identity_db",
    "load_session",
    "session_active",
    "verify_password",
    "write_session",
]
