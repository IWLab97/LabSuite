"""SQLite identity store (pysuite.db schema v1)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, selectinload, sessionmaker
from sqlalchemy.pool import StaticPool

from pycommon import APP_PYSUITE
from pycommon.identity.models import SuiteRole, User
from pycommon.identity.orm import Base, SchemaMetaRow, UserRoleRow, UserRow
from pycommon.identity.passwords import hash_password, verify_password
from pycommon.paths import resolve_db_path

SCHEMA_VERSION = 1
SCHEMA_VERSION_KEY = "schema_version"
APP_KEY = APP_PYSUITE


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _is_memory(db_path: Path | str | None) -> bool:
    return db_path == ":memory:" or (
        isinstance(db_path, Path) and db_path.name == ":memory:"
    )


def make_engine(db_path: Path | str | None = None, *, echo: bool = False) -> Engine:
    if _is_memory(db_path):
        return create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
            echo=echo,
        )
    path = resolve_db_path(APP_KEY, db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{path.resolve().as_posix()}", echo=echo)


def write_schema_version(engine: Engine, version: int = SCHEMA_VERSION) -> None:
    with Session(engine) as session:
        session.merge(SchemaMetaRow(key=SCHEMA_VERSION_KEY, value=str(version)))
        session.commit()


def read_schema_version(engine: Engine) -> int | None:
    with engine.connect() as connection:
        exists = connection.execute(
            text(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='schema_meta'"
            )
        ).fetchone()
        if exists is None:
            return None
        row = connection.execute(
            text("SELECT value FROM schema_meta WHERE key = :key"),
            {"key": SCHEMA_VERSION_KEY},
        ).fetchone()
        if row is None:
            return None
        try:
            return int(row[0])
        except ValueError:
            return None


def init_identity_db(engine: Engine) -> Engine:
    version = read_schema_version(engine)
    if version is None:
        Base.metadata.create_all(engine)
        write_schema_version(engine, SCHEMA_VERSION)
        return engine
    if version > SCHEMA_VERSION:
        raise RuntimeError(
            f"pysuite.db schema {version} is newer than this app "
            f"(supports {SCHEMA_VERSION})"
        )
    if version < SCHEMA_VERSION:
        Base.metadata.create_all(engine)
        write_schema_version(engine, SCHEMA_VERSION)
    return engine


class IdentityStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    @classmethod
    def open(cls, db_path: Path | str | None = None) -> IdentityStore:
        engine = init_identity_db(make_engine(db_path))
        factory = sessionmaker(bind=engine, expire_on_commit=False, class_=Session)
        return cls(factory)

    def count_users(self) -> int:
        with self._session_factory() as session:
            return len(session.scalars(select(UserRow)).all())

    def list_users(self) -> list[User]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(UserRow)
                .options(selectinload(UserRow.roles))
                .order_by(UserRow.username)
            ).all()
            return [self._to_domain(row) for row in rows]

    def get_by_username(self, username: str) -> User | None:
        cleaned = username.strip()
        if not cleaned:
            return None
        with self._session_factory() as session:
            row = session.scalars(
                select(UserRow)
                .where(UserRow.username == cleaned)
                .options(selectinload(UserRow.roles))
            ).first()
            return self._to_domain(row) if row is not None else None

    def get(self, user_id: str) -> User | None:
        with self._session_factory() as session:
            row = session.scalars(
                select(UserRow)
                .where(UserRow.id == user_id)
                .options(selectinload(UserRow.roles))
            ).first()
            return self._to_domain(row) if row is not None else None

    def bootstrap_superuser(
        self, username: str, password: str, *, display_name: str = ""
    ) -> User:
        if self.count_users() > 0:
            raise ValueError("Identity store already has users")
        return self.create_user(
            username,
            password,
            display_name=display_name,
            roles=[SuiteRole.SUPERUSER],
            active=True,
        )

    def create_user(
        self,
        username: str,
        password: str,
        *,
        display_name: str = "",
        roles: list[SuiteRole] | None = None,
        active: bool = True,
    ) -> User:
        cleaned = username.strip()
        if not cleaned:
            raise ValueError("Username must not be empty")
        if self.get_by_username(cleaned) is not None:
            raise ValueError(f"Username already exists: {cleaned}")
        password_hash, salt = hash_password(password)
        now = _utc_now()
        resolved_roles = list(roles or [SuiteRole.TECNICO])
        user = User(
            username=cleaned,
            display_name=display_name.strip(),
            password_hash=password_hash,
            salt=salt,
            active=active,
            roles=resolved_roles,
            created_at=now,
            updated_at=now,
        )
        with self._session_factory() as session:
            session.add(self._to_row(user))
            session.commit()
        return user

    def update_user(
        self,
        user_id: str,
        *,
        display_name: str | None = None,
        roles: list[SuiteRole] | None = None,
        active: bool | None = None,
        password: str | None = None,
    ) -> User:
        with self._session_factory() as session:
            row = session.scalars(
                select(UserRow)
                .where(UserRow.id == user_id)
                .options(selectinload(UserRow.roles))
            ).first()
            if row is None:
                raise KeyError(f"User not found: {user_id}")
            if display_name is not None:
                row.display_name = display_name.strip()
            if active is not None:
                row.active = active
            if password is not None:
                password_hash, salt = hash_password(password)
                row.password_hash = password_hash
                row.salt = salt
            if roles is not None:
                row.roles.clear()
                for role in roles:
                    row.roles.append(
                        UserRoleRow(id=str(uuid4()), user_id=row.id, role=role.value)
                    )
            row.updated_at = _utc_now()
            session.commit()
            session.refresh(row)
            return self._to_domain(row)

    def authenticate(self, username: str, password: str) -> User:
        user = self.get_by_username(username)
        if user is None or not user.active:
            raise ValueError("Invalid username or password")
        if not verify_password(password, user.password_hash, user.salt):
            raise ValueError("Invalid username or password")
        return user

    @staticmethod
    def _to_domain(row: UserRow) -> User:
        return User(
            id=row.id,
            username=row.username,
            display_name=row.display_name or "",
            password_hash=row.password_hash,
            salt=row.salt,
            active=bool(row.active),
            roles=[SuiteRole(item.role) for item in row.roles],
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def _to_row(user: User) -> UserRow:
        row = UserRow(
            id=user.id,
            username=user.username,
            display_name=user.display_name,
            password_hash=user.password_hash,
            salt=user.salt,
            active=user.active,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
        for role in user.roles:
            row.roles.append(
                UserRoleRow(id=str(uuid4()), user_id=user.id, role=role.value)
            )
        return row
