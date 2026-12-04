"""Router de configuración global del negocio.

Endpoints:
    GET /api/settings  — configuración vigente (cualquier usuario autenticado)
    PUT /api/settings  — cambia ``business_mode`` (solo ADMIN)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend_trade_manager.application.use_cases.get_store_settings import GetStoreSettings
from backend_trade_manager.application.use_cases.update_store_settings import UpdateStoreSettings
from backend_trade_manager.domain.models.store_settings import BusinessMode, StoreSettings
from backend_trade_manager.domain.ports.store_settings_repository import StoreSettingsRepository
from backend_trade_manager.infrastructure.web.dependencies import (
    get_session,
    get_store_settings_repo,
    require_admin,
    require_auth,
)

router = APIRouter(prefix="/api/settings", tags=["settings"])


class StoreSettingsResponse(BaseModel):
    business_mode: str
    available_modes: list[str]
    updated_at: str


class StoreSettingsUpdateRequest(BaseModel):
    business_mode: str


def _to_response(settings: StoreSettings) -> StoreSettingsResponse:
    """Serializa la configuración."""
    return StoreSettingsResponse(
        business_mode=settings.business_mode.value,
        available_modes=[m.value for m in BusinessMode],
        updated_at=settings.updated_at.isoformat(),
    )


@router.get("", response_model=StoreSettingsResponse)
def get_settings(
    session: Session = Depends(get_session),
    repo: StoreSettingsRepository = Depends(get_store_settings_repo),
    _auth: dict = Depends(require_auth),
):
    """Retorna la configuración (la UI adapta el POS según ``business_mode``)."""
    settings = GetStoreSettings(repo).execute()
    session.commit()  # por si se creó la fila por defecto
    return _to_response(settings)


@router.put("", response_model=StoreSettingsResponse)
def update_settings(
    body: StoreSettingsUpdateRequest,
    session: Session = Depends(get_session),
    repo: StoreSettingsRepository = Depends(get_store_settings_repo),
    _auth: dict = Depends(require_admin),
):
    """Cambia el modo de negocio (``SIMPLE`` | ``VARIANTS`` | ``WEIGHTED``)."""
    try:
        settings = UpdateStoreSettings(repo).execute(body.business_mode.strip().upper())
        session.commit()
    except ValueError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Modo inválido. Valores: {[m.value for m in BusinessMode]}",
        ) from exc
    return _to_response(settings)
