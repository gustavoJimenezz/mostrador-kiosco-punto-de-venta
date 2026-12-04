"""Router de sesiones de caja (arqueo).

Endpoints:
    GET  /api/cash/state                — estado de la sesión abierta
    POST /api/cash/open                 — abre una sesión (o retorna la existente)
    GET  /api/cash/profit               — rentabilidad de la sesión abierta
    POST /api/cash/close                — cierra la sesión activa
    POST /api/cash/movements            — movimiento manual (ingreso/egreso)
    GET  /api/cash/history              — sesiones por rango de fechas
    GET  /api/cash/movements/{id}       — movimientos de una sesión

Los totales se informan por medio de pago (``totals_by_payment_method``),
calculados desde ``sale_payments``; solo el código ``CASH`` suma al
efectivo esperado.
"""

from __future__ import annotations

from datetime import date as date_type
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend_trade_manager.application.use_cases.add_cash_movement import AddCashMovement
from backend_trade_manager.application.use_cases.close_cash_close import CloseCashClose
from backend_trade_manager.application.use_cases.errors import NoOpenCashCloseError
from backend_trade_manager.application.use_cases.get_or_open_cash_close import GetOrOpenCashClose
from backend_trade_manager.application.use_cases.list_cash_closes import ListCashCloses
from backend_trade_manager.domain.models.cash_close import CashCloseSummary
from backend_trade_manager.domain.ports.payment_method_repository import PaymentMethodRepository
from backend_trade_manager.infrastructure.persistence.mariadb_cash_repository import MariadbCashRepository
from backend_trade_manager.infrastructure.web.dependencies import (
    get_cash_repo,
    get_payment_method_repo,
    get_session,
    require_auth,
)
from backend_trade_manager.infrastructure.web.schemas import parse_decimal

router = APIRouter(prefix="/api/cash", tags=["cash"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class PaymentMethodTotal(BaseModel):
    code: str
    name: str
    total: str


class CashStateResponse(BaseModel):
    id: Optional[int]
    is_open: bool
    user_id: Optional[int]
    opened_at: Optional[str]
    opening_amount: str
    totals_by_payment_method: list[PaymentMethodTotal]
    movements_total: str
    total_sales: str
    expected_cash: str


class OpenCashRequest(BaseModel):
    opening_amount: str = "0.00"


class CloseCashRequest(BaseModel):
    closing_amount: str


class AddMovementRequest(BaseModel):
    cash_close_id: int
    amount: str  # positivo = ingreso, negativo = egreso
    description: str


class MovementResponse(BaseModel):
    id: int
    cash_close_id: int
    amount: str
    description: str
    created_at: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _method_totals(
    summary: CashCloseSummary, pm_repo: PaymentMethodRepository
) -> list[PaymentMethodTotal]:
    """Totales por medio: todos los medios activos + los inactivos con ventas.

    Args:
        summary: Resumen de la sesión.
        pm_repo: Repositorio de medios de pago.

    Returns:
        Lista ordenada por id de medio de pago.
    """
    totals = summary.totals_by_method
    return [
        PaymentMethodTotal(
            code=m.code,
            name=m.name,
            total=str(totals.get(m.code, Decimal("0.00"))),
        )
        for m in pm_repo.list_all(include_inactive=True)
        if m.is_active or m.code in totals
    ]


def _state(
    summary: Optional[CashCloseSummary], pm_repo: PaymentMethodRepository
) -> CashStateResponse:
    """Construye el estado de caja (vacío si no hay sesión abierta)."""
    if summary is None:
        return CashStateResponse(
            id=None,
            is_open=False,
            user_id=None,
            opened_at=None,
            opening_amount="0.00",
            totals_by_payment_method=[],
            movements_total="0.00",
            total_sales="0.00",
            expected_cash="0.00",
        )
    cc = summary.cash_close
    return CashStateResponse(
        id=cc.id,
        is_open=cc.is_open,
        user_id=cc.user_id,
        opened_at=cc.opened_at.isoformat(),
        opening_amount=str(cc.opening_amount),
        totals_by_payment_method=_method_totals(summary, pm_repo),
        movements_total=str(summary.movements_total),
        total_sales=str(summary.total_sales),
        expected_cash=str(summary.expected_cash),
    )


def _margin(summary: CashCloseSummary) -> Optional[str]:
    """Margen sobre ventas de una sesión cerrada (ganancia / ventas × 100)."""
    gross = summary.cash_close.gross_profit_estimate
    if gross is None:
        return None
    revenue = summary.total_sales
    if revenue == 0:
        return "0.00"
    return str((Decimal(str(gross)) / revenue * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/state", response_model=CashStateResponse)
def get_cash_state(
    cash_repo: MariadbCashRepository = Depends(get_cash_repo),
    pm_repo: PaymentMethodRepository = Depends(get_payment_method_repo),
    _auth: dict = Depends(require_auth),
):
    """Estado de la sesión abierta (``is_open=false`` si no hay ninguna)."""
    cash_close = cash_repo.get_open()
    summary = cash_repo.get_summary(cash_close) if cash_close is not None else None
    return _state(summary, pm_repo)


@router.post("/open", response_model=CashStateResponse)
def open_cash(
    body: OpenCashRequest,
    session: Session = Depends(get_session),
    cash_repo: MariadbCashRepository = Depends(get_cash_repo),
    pm_repo: PaymentMethodRepository = Depends(get_payment_method_repo),
    auth: dict = Depends(require_auth),
):
    """Abre una sesión a nombre del usuario autenticado o retorna la existente."""
    opening_amount = parse_decimal(body.opening_amount, "opening_amount")
    try:
        cash_close = GetOrOpenCashClose(cash_repo).execute(
            user_id=int(auth["user_id"]), opening_amount=opening_amount
        )
        session.commit()
    except ValueError as exc:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _state(cash_repo.get_summary(cash_close), pm_repo)


@router.get("/profit")
def get_profit(
    cash_repo: MariadbCashRepository = Depends(get_cash_repo),
    _auth: dict = Depends(require_auth),
):
    """Rentabilidad estimada de la sesión abierta (ceros si no hay)."""
    cash_close = cash_repo.get_open()
    if cash_close is None:
        return {
            "total_revenue": "0.00",
            "total_cost_estimate": "0.00",
            "gross_profit": "0.00",
            "margin_percent": "0.00",
            "total_sales_count": 0,
        }
    data = cash_repo.get_profit_data(cash_close.id)
    return {
        "total_revenue": str(data["total_revenue"]),
        "total_cost_estimate": str(data["total_cost_estimate"]),
        "gross_profit": str(data["gross_profit"]),
        "margin_percent": str(data["margin_percent"]),
        "total_sales_count": data["total_sales_count"],
    }


@router.post("/close")
def close_cash(
    body: CloseCashRequest,
    session: Session = Depends(get_session),
    cash_repo: MariadbCashRepository = Depends(get_cash_repo),
    pm_repo: PaymentMethodRepository = Depends(get_payment_method_repo),
    _auth: dict = Depends(require_auth),
):
    """Cierra la sesión activa; la rentabilidad se calcula en el servidor."""
    closing_amount = parse_decimal(body.closing_amount, "closing_amount")
    try:
        result = CloseCashClose(cash_repo, cash_repo).execute(closing_amount)
    except NoOpenCashCloseError as exc:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    summary, profit = result.summary, result.profit
    closed = summary.cash_close
    return {
        "id": closed.id,
        "closed_at": closed.closed_at.isoformat() if closed.closed_at else None,
        "closing_amount": str(closed.closing_amount),
        "totals_by_payment_method": [t.model_dump() for t in _method_totals(summary, pm_repo)],
        "total_sales": str(summary.total_sales),
        "expected_cash": str(summary.expected_cash),
        "cash_difference": str(summary.cash_difference) if summary.cash_difference is not None else None,
        "gross_profit": str(profit["gross_profit"]),
        "total_cost_estimate": str(profit["total_cost_estimate"]),
        "margin_percent": str(profit["margin_percent"]),
        "total_sales_count": profit["total_sales_count"],
    }


@router.post("/movements", response_model=MovementResponse)
def add_movement(
    body: AddMovementRequest,
    session: Session = Depends(get_session),
    cash_repo: MariadbCashRepository = Depends(get_cash_repo),
    _auth: dict = Depends(require_auth),
):
    """Registra un movimiento manual (signo + ingreso, signo − egreso)."""
    amount = parse_decimal(body.amount, "amount")
    cash_close = cash_repo.get_by_id(body.cash_close_id)
    if cash_close is None:
        raise HTTPException(status_code=404, detail="Sesión de caja no encontrada.")
    if not cash_close.is_open:
        raise HTTPException(status_code=409, detail="La sesión de caja está cerrada.")
    try:
        movement = AddCashMovement(cash_repo).execute(
            cash_close_id=body.cash_close_id,
            amount=amount,
            description=body.description,
        )
        session.commit()
    except ValueError as exc:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return MovementResponse(
        id=movement.id,
        cash_close_id=movement.cash_close_id,
        amount=str(movement.amount),
        description=movement.description,
        created_at=movement.created_at.isoformat(),
    )


@router.get("/history")
def list_cash_history(
    start: str = Query(..., description="Fecha inicio YYYY-MM-DD"),
    end: str = Query(..., description="Fecha fin YYYY-MM-DD"),
    cash_repo: MariadbCashRepository = Depends(get_cash_repo),
    pm_repo: PaymentMethodRepository = Depends(get_payment_method_repo),
    _auth: dict = Depends(require_auth),
):
    """Lista las sesiones de caja abiertas dentro del rango de fechas."""
    try:
        start_date = date_type.fromisoformat(start)
        end_date = date_type.fromisoformat(end)
        summaries = ListCashCloses(cash_repo).execute(start_date, end_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    result = []
    for s in summaries:
        cc = s.cash_close
        result.append(
            {
                "id": cc.id,
                "user_id": cc.user_id,
                "opened_at": cc.opened_at.isoformat(),
                "closed_at": cc.closed_at.isoformat() if cc.closed_at else None,
                "is_open": cc.is_open,
                "opening_amount": str(cc.opening_amount),
                "closing_amount": str(cc.closing_amount) if cc.closing_amount is not None else None,
                "totals_by_payment_method": [t.model_dump() for t in _method_totals(s, pm_repo)],
                "movements_total": str(s.movements_total),
                "total_sales": str(s.total_sales),
                "expected_cash": str(s.expected_cash),
                "cash_difference": str(s.cash_difference) if s.cash_difference is not None else None,
                "gross_profit": str(cc.gross_profit_estimate) if cc.gross_profit_estimate is not None else None,
                "total_cost_estimate": str(cc.total_cost_estimate) if cc.total_cost_estimate is not None else None,
                "margin_percent": _margin(s),
            }
        )
    return result


@router.get("/movements/{cash_close_id}")
def list_movements_for_close(
    cash_close_id: int,
    cash_repo: MariadbCashRepository = Depends(get_cash_repo),
    _auth: dict = Depends(require_auth),
):
    """Lista los movimientos manuales de una sesión de caja."""
    return [
        {
            "id": m.id,
            "cash_close_id": m.cash_close_id,
            "amount": str(m.amount),
            "description": m.description,
            "created_at": m.created_at.isoformat(),
        }
        for m in cash_repo.list_by_cash_close(cash_close_id)
    ]
