"""Caso de uso: registrar un movimiento manual de caja.

Permite al cajero ingresar o egresar efectivo manualmente dentro de
una sesión de caja abierta (ej: gasto, pago a proveedor, retiro,
reposición de cambio).

El signo del monto determina la dirección y debe coincidir con el tipo:
- Positivo: ingreso de efectivo (``INCOME``).
- Negativo: egreso (``EXPENSE``, ``WITHDRAWAL``, ``SUPPLIER_PAYMENT``).
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from backend_trade_manager.domain.models.cash_movement import CashMovement, CashMovementType
from backend_trade_manager.domain.ports.cash_repository import CashMovementRepository


class AddCashMovement:
    """Registra un movimiento manual (ingreso o egreso) en el arqueo activo.

    Args:
        movement_repo: Repositorio de movimientos de caja.

    Examples:
        >>> uc = AddCashMovement(repo)
        >>> ingreso = uc.execute(
        ...     cash_close_id=1,
        ...     movement_type=CashMovementType.INCOME,
        ...     amount=Decimal("2000.00"),
        ...     description="Fondo de cambio",
        ... )
        >>> egreso = uc.execute(
        ...     cash_close_id=1,
        ...     movement_type=CashMovementType.EXPENSE,
        ...     amount=Decimal("-500.00"),
        ...     description="Flete",
        ... )
    """

    def __init__(self, movement_repo: CashMovementRepository) -> None:
        self._movement_repo = movement_repo

    def execute(
        self,
        cash_close_id: int,
        movement_type: CashMovementType,
        amount: Decimal,
        description: str,
    ) -> CashMovement:
        """Persiste el movimiento manual en el arqueo de caja indicado.

        Args:
            cash_close_id: ID del arqueo de caja donde registrar el movimiento.
            movement_type: Tipo del movimiento (define si es gasto, retiro, etc.).
            amount: Monto del movimiento (positivo = ingreso, negativo = egreso).
                No puede ser cero.
            description: Texto descriptivo del movimiento (requerido).

        Returns:
            CashMovement persistido con ``id`` asignado.

        Raises:
            ValueError: Si el monto es cero, la descripción está vacía o el
                signo no coincide con el tipo.
        """
        movement = CashMovement(
            cash_close_id=cash_close_id,
            movement_type=movement_type,
            amount=amount,
            description=description.strip(),
            created_at=datetime.now(),
        )
        return self._movement_repo.save(movement)
