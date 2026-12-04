"""Caso de uso: anular una venta y reponer el stock."""

from __future__ import annotations

from uuid import UUID

from backend_trade_manager.application.use_cases.errors import ConflictError, NotFoundError
from backend_trade_manager.domain.ports.sale_repository import SaleRepository


class CancelSale:
    """Anula una venta (soft delete) y registra movimientos SALE_CANCEL.

    Args:
        sale_repo: Persistencia de ventas.
    """

    def __init__(self, sale_repo: SaleRepository) -> None:
        self._sale_repo = sale_repo

    def execute(self, sale_id: UUID) -> None:
        """Anula la venta indicada.

        Args:
            sale_id: UUID de la venta.

        Raises:
            NotFoundError: Si la venta no existe.
            ConflictError: Si ya estaba anulada.
        """
        sale = self._sale_repo.get_by_id(sale_id)
        if sale is None:
            raise NotFoundError(f"Venta {sale_id} no encontrada.")
        if sale.is_cancelled:
            raise ConflictError(f"La venta {sale_id} ya está anulada.")
        try:
            self._sale_repo.cancel(sale_id)
        except ValueError as exc:
            # Carrera: otra terminal la anuló entre la lectura y el bloqueo.
            raise ConflictError(str(exc)) from exc
