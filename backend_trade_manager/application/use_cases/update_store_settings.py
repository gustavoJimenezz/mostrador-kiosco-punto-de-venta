"""Caso de uso: cambiar el modo de negocio (business_mode)."""

from __future__ import annotations

from backend_trade_manager.domain.models.store_settings import BusinessMode, StoreSettings
from backend_trade_manager.domain.ports.store_settings_repository import StoreSettingsRepository


class UpdateStoreSettings:
    """Actualiza la configuración global. El caller hace commit.

    Args:
        settings_repo: Repositorio de configuración.
    """

    def __init__(self, settings_repo: StoreSettingsRepository) -> None:
        self._repo = settings_repo

    def execute(self, business_mode: BusinessMode | str) -> StoreSettings:
        """Cambia el modo de negocio.

        Args:
            business_mode: ``SIMPLE``, ``VARIANTS`` o ``WEIGHTED``.

        Returns:
            Configuración actualizada.

        Raises:
            ValueError: Si el modo no es válido.
        """
        settings = self._repo.get()
        settings.change_mode(business_mode)
        return self._repo.save(settings)
