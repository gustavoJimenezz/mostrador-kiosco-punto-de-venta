"""Entidad de dominio StoreSettings (configuración global del negocio).

``business_mode`` solo determina cómo se presenta el POS en la interfaz;
el dominio siempre opera con variantes y cantidades decimales:

- ``SIMPLE``: una presentación por producto, oculta en la UI (kiosco, almacén).
- ``VARIANTS``: la UI muestra y permite elegir presentaciones (indumentaria).
- ``WEIGHTED``: la UI prioriza el ingreso de peso/medida (verdulería, fiambrería).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

STORE_SETTINGS_ID = 1
"""La configuración es una fila única."""


class BusinessMode(str, Enum):
    """Modo de presentación del POS."""

    SIMPLE = "SIMPLE"
    VARIANTS = "VARIANTS"
    WEIGHTED = "WEIGHTED"


@dataclass
class StoreSettings:
    """Configuración global del negocio.

    Attributes:
        business_mode: Modo de presentación del POS.
        updated_at: Momento de la última modificación.
        id: Siempre ``STORE_SETTINGS_ID``.
    """

    business_mode: BusinessMode = BusinessMode.SIMPLE
    updated_at: datetime = field(default_factory=datetime.now)
    id: int = STORE_SETTINGS_ID

    def __post_init__(self) -> None:
        """Normaliza ``business_mode`` a ``BusinessMode``.

        Raises:
            ValueError: Si el modo no es válido.
        """
        self.business_mode = BusinessMode(self.business_mode)

    def change_mode(self, mode: BusinessMode | str, when: datetime | None = None) -> None:
        """Cambia el modo de negocio.

        Args:
            mode: Nuevo modo.
            when: Momento del cambio (por defecto: ahora).

        Raises:
            ValueError: Si el modo no es válido.
        """
        self.business_mode = BusinessMode(mode)
        self.updated_at = when or datetime.now()
