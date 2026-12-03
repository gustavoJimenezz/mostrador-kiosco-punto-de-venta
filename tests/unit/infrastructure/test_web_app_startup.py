"""Tests unitarios del arranque de la app web (validación de entorno y esquema).

No requieren MariaDB: el contexto de migración de Alembic se mockea.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from src.infrastructure.web.app import _get_database_url, _verify_schema_is_current

_MARIADB_URL = "mysql+pymysql://pos:pos@localhost:3306/kiosco_pos"


# ---------------------------------------------------------------------------
# _get_database_url
# ---------------------------------------------------------------------------


def test_get_database_url_returns_mariadb_url(monkeypatch: pytest.MonkeyPatch) -> None:
    """Devuelve la URL cuando apunta a MariaDB."""
    monkeypatch.setenv("DATABASE_URL", _MARIADB_URL)
    assert _get_database_url() == _MARIADB_URL


def test_get_database_url_fails_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sin DATABASE_URL la app no arranca."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="no está definida"):
        _get_database_url()


def test_get_database_url_rejects_sqlite(monkeypatch: pytest.MonkeyPatch) -> None:
    """Una URL SQLite se rechaza: MariaDB es la única base soportada."""
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./dev.db")
    with pytest.raises(RuntimeError, match="debe apuntar a MariaDB"):
        _get_database_url()


# ---------------------------------------------------------------------------
# _verify_schema_is_current
# ---------------------------------------------------------------------------


def _patch_current_heads(heads: tuple[str, ...]):
    """Mockea la revisión que Alembic lee de la tabla ``alembic_version``."""
    context = MagicMock()
    context.get_current_heads.return_value = heads
    return patch(
        "alembic.runtime.migration.MigrationContext.configure",
        return_value=context,
    )


def _expected_heads() -> tuple[str, ...]:
    """Lee el head real del directorio ``alembic/versions``."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    from src.infrastructure.web.app import _ALEMBIC_INI

    return tuple(ScriptDirectory.from_config(Config(str(_ALEMBIC_INI))).get_heads())


def test_verify_schema_passes_when_at_head() -> None:
    """No lanza excepción si la base está en la última revisión."""
    with _patch_current_heads(_expected_heads()):
        _verify_schema_is_current(MagicMock())


def test_verify_schema_fails_when_outdated() -> None:
    """Lanza RuntimeError si hay migraciones pendientes."""
    with _patch_current_heads(("revision_vieja",)):
        with pytest.raises(RuntimeError, match="alembic upgrade head"):
            _verify_schema_is_current(MagicMock())


def test_verify_schema_fails_when_database_empty() -> None:
    """Lanza RuntimeError si la base nunca fue migrada."""
    with _patch_current_heads(()):
        with pytest.raises(RuntimeError, match="vacío"):
            _verify_schema_is_current(MagicMock())
