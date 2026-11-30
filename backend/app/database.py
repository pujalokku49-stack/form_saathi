import os
import re
import sqlite3
from pathlib import Path
from typing import Any


_DATABASE_URL = os.getenv("FORMSAATHI_DATABASE_URL", "").strip()
_USE_POSTGRES = _DATABASE_URL.startswith(("postgres://", "postgresql://", "postgresql+psycopg://"))
_TEXT = None
_ENGINE = None
INTEGRITY_ERRORS = (sqlite3.IntegrityError,)

if _USE_POSTGRES:
    try:
        from sqlalchemy import create_engine, text
        from sqlalchemy.exc import IntegrityError
    except ImportError as exc:
        raise RuntimeError(
            "PostgreSQL requires SQLAlchemy and psycopg. Install backend/requirements.txt."
        ) from exc
    sqlalchemy_url = _DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
    sqlalchemy_url = sqlalchemy_url.replace("postgresql://", "postgresql+psycopg://", 1)
    _ENGINE = create_engine(sqlalchemy_url, pool_pre_ping=True)
    _TEXT = text
    INTEGRITY_ERRORS = (sqlite3.IntegrityError, IntegrityError)


class Result:
    def __init__(self, result: Any):
        self._result = result
        self.lastrowid = getattr(result, "lastrowid", None)

    def fetchone(self):
        row = self._result.fetchone()
        return dict(row._mapping) if row is not None and hasattr(row, "_mapping") else (
            dict(row) if row is not None else None
        )

    def fetchall(self):
        rows = self._result.fetchall()
        return [dict(row._mapping) if hasattr(row, "_mapping") else dict(row) for row in rows]

    def __iter__(self):
        for row in self._result:
            yield dict(row._mapping) if hasattr(row, "_mapping") else dict(row)


class Connection:
    def __init__(self, raw: Any, postgres: bool):
        self.raw = raw
        self.postgres = postgres

    def execute(self, query: str, params: Any = ()):
        if self.postgres:
            names = iter(range(len(params)))
            statement = re.sub(r"\?", lambda _: f":p{next(names)}", query)
            bound = {f"p{i}": value for i, value in enumerate(params)}
            return Result(self.raw.execute(_TEXT(statement), bound))
        return Result(self.raw.execute(query, params))

    def commit(self):
        self.raw.commit()

    def close(self):
        self.raw.close()


def connect() -> Connection:
    if _USE_POSTGRES:
        return Connection(_ENGINE.connect(), True)
    configured_url = os.getenv("FORMSAATHI_DATABASE_URL", "").strip()
    if configured_url.startswith("sqlite:///"):
        configured_path = configured_url.removeprefix("sqlite:///")
    else:
        configured_path = os.getenv(
            "FORMSAATHI_SQLITE_PATH",
            str(Path(__file__).resolve().parents[1] / "form_saathi.db"),
        )
    db_path = Path(configured_path)
    if not db_path.is_absolute():
        db_path = Path(__file__).resolve().parents[2] / db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(db_path)
    raw.row_factory = sqlite3.Row
    raw.execute("PRAGMA foreign_keys = ON")
    return Connection(raw, False)


def database_kind() -> str:
    return "postgresql" if _USE_POSTGRES else "sqlite"


def initialize_schema():
    if _USE_POSTGRES:
        statements = [
            "CREATE TABLE IF NOT EXISTS users (id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE, is_demo INTEGER NOT NULL DEFAULT 0, expires_at BIGINT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS profiles (user_id BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, age INTEGER, gender TEXT, state TEXT, district TEXT, annual_income BIGINT, residence TEXT, category TEXT, occupation TEXT, disability INTEGER DEFAULT 0)",
            "CREATE TABLE IF NOT EXISTS scheme_categories (id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL)",
            "CREATE TABLE IF NOT EXISTS schemes (id TEXT PRIMARY KEY, category_id TEXT NOT NULL REFERENCES scheme_categories(id), name TEXT NOT NULL, source_url TEXT NOT NULL, data TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS scheme_requirements (scheme_id TEXT REFERENCES schemes(id) ON DELETE CASCADE, requirement_id TEXT, label TEXT NOT NULL, rule_type TEXT NOT NULL, field TEXT NOT NULL, rule_value TEXT, PRIMARY KEY(scheme_id, requirement_id))",
            "CREATE TABLE IF NOT EXISTS required_documents (scheme_id TEXT REFERENCES schemes(id) ON DELETE CASCADE, document_id TEXT, name TEXT NOT NULL, purpose TEXT NOT NULL, how_to_get TEXT NOT NULL, official_url TEXT, PRIMARY KEY(scheme_id, document_id))",
            "CREATE TABLE IF NOT EXISTS saved_schemes (user_id BIGINT REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT REFERENCES schemes(id), PRIMARY KEY(user_id, scheme_id))",
            "CREATE TABLE IF NOT EXISTS document_status (user_id BIGINT REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT, document_id TEXT, status TEXT DEFAULT 'Missing', PRIMARY KEY(user_id, scheme_id, document_id), FOREIGN KEY(scheme_id, document_id) REFERENCES required_documents(scheme_id, document_id))",
            "CREATE TABLE IF NOT EXISTS assessments (user_id BIGINT REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT REFERENCES schemes(id), report TEXT, PRIMARY KEY(user_id, scheme_id))",
            "CREATE TABLE IF NOT EXISTS preparations (user_id BIGINT REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT REFERENCES schemes(id), data TEXT, PRIMARY KEY(user_id, scheme_id))",
            "CREATE TABLE IF NOT EXISTS chat_history (id BIGSERIAL PRIMARY KEY, user_id BIGINT REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT, role TEXT, content TEXT)",
        ]
    else:
        statements = [
            "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, is_demo INTEGER NOT NULL DEFAULT 0, expires_at INTEGER NOT NULL)",
            "CREATE TABLE IF NOT EXISTS profiles (user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, age INTEGER, gender TEXT, state TEXT, district TEXT, annual_income INTEGER, residence TEXT, category TEXT, occupation TEXT, disability INTEGER DEFAULT 0)",
            "CREATE TABLE IF NOT EXISTS scheme_categories (id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL)",
            "CREATE TABLE IF NOT EXISTS schemes (id TEXT PRIMARY KEY, category_id TEXT NOT NULL REFERENCES scheme_categories(id), name TEXT NOT NULL, source_url TEXT NOT NULL, data TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS scheme_requirements (scheme_id TEXT REFERENCES schemes(id) ON DELETE CASCADE, requirement_id TEXT, label TEXT NOT NULL, rule_type TEXT NOT NULL, field TEXT NOT NULL, rule_value TEXT, PRIMARY KEY(scheme_id, requirement_id))",
            "CREATE TABLE IF NOT EXISTS required_documents (scheme_id TEXT REFERENCES schemes(id) ON DELETE CASCADE, document_id TEXT, name TEXT NOT NULL, purpose TEXT NOT NULL, how_to_get TEXT NOT NULL, official_url TEXT, PRIMARY KEY(scheme_id, document_id))",
            "CREATE TABLE IF NOT EXISTS saved_schemes (user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT REFERENCES schemes(id), PRIMARY KEY(user_id, scheme_id))",
            "CREATE TABLE IF NOT EXISTS document_status (user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT, document_id TEXT, status TEXT DEFAULT 'Missing', PRIMARY KEY(user_id, scheme_id, document_id), FOREIGN KEY(scheme_id, document_id) REFERENCES required_documents(scheme_id, document_id))",
            "CREATE TABLE IF NOT EXISTS assessments (user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT REFERENCES schemes(id), report TEXT, PRIMARY KEY(user_id, scheme_id))",
            "CREATE TABLE IF NOT EXISTS preparations (user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT REFERENCES schemes(id), data TEXT, PRIMARY KEY(user_id, scheme_id))",
            "CREATE TABLE IF NOT EXISTS chat_history (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, scheme_id TEXT, role TEXT, content TEXT)",
        ]
    db = connect()
    try:
        for statement in statements:
            db.execute(statement)
        db.commit()
    finally:
        db.close()
