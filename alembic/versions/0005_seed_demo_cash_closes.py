"""Seed de PRUEBA: sesiones de caja cerradas con ventas para desarrollo.

⚠️  SOLO DE PRUEBA. Datos ficticios para probar el historial de caja, el
historial de ventas y el reporte de ganancia. NO aplicar en producción: antes
de desplegar, eliminar este archivo o hacer ``alembic downgrade 0004_cash_movement_type``.

Contenido (requiere el catálogo de ``0003_seed_demo_kiosco``):
- 6 sesiones cerradas en los días previos a la migración (08:00 a 21:00),
  operadas por el primer usuario administrador.
- 8 a 16 ventas por sesión con 1 a 4 ítems; precios y costos históricos
  calculados como el servidor (``costo × (1 + margen/100)``, HALF_UP, subtotal
  redondeado por línea, total = suma de subtotales).
- Pagos CASH / DEBIT / TRANSFER, con algunos pagos mixtos.
- Una venta anulada en algunas sesiones (con ``SALE_CANCEL`` que repone stock).
- Movimientos de caja (gasto, pago a proveedor, retiro, ingreso).
- ``closing_amount`` = efectivo esperado ± una diferencia chica en algunas sesiones.
- Todo descuento de stock se registra en ``stock_movements``; nunca deja stock negativo.

Determinístico (``random.Random`` con semilla fija y UUIDs ``uuid5``). Idempotente:
no hace nada si las ventas del seed ya existen.

Revision ID: 0005_seed_demo_cash_closes
Revises: 0004_cash_movement_type
Create Date: 2026-12-12 00:00:00.000000
"""

import random
import uuid
from datetime import datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_seed_demo_cash_closes"
down_revision: Union[str, Sequence[str], None] = "0004_cash_movement_type"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SEED_NOTE = "Seed de prueba (0005_seed_demo_cash_closes)"
SEED_NAMESPACE = uuid.UUID("5e0d0005-0000-4000-8000-00000000ca5e")
RANDOM_SEED = 20261212

SESSIONS = 6
MAX_SALES_PER_SESSION = 16
OPEN_TIME = time(8, 0)
CLOSE_TIME = time(21, 0)

CENTS = Decimal("0.01")
MILLIS = Decimal("0.001")
FRACTIONAL_UNITS = {"KG", "GR", "LT", "ML", "MT", "CM", "M2"}

OPENING_AMOUNTS = ["10000.00", "15000.00", "20000.00"]
CASH_DIFFERENCES = ["0.00", "0.00", "0.00", "-150.00", "200.00", "-50.00"]
# (tipo, monto, descripción): el signo sigue la convención de AddCashMovement.
CASH_MOVEMENTS = [
    ("EXPENSE", "-2500.00", "Artículos de limpieza"),
    ("EXPENSE", "-1800.00", "Bolsas"),
    ("SUPPLIER_PAYMENT", "-18000.00", "Pago a distribuidor de bebidas"),
    ("SUPPLIER_PAYMENT", "-9500.00", "Pago a proveedor de golosinas"),
    ("WITHDRAWAL", "-20000.00", "Retiro del dueño"),
    ("INCOME", "5000.00", "Reposición de cambio"),
]


def _money(value: Decimal) -> Decimal:
    """Redondea a centavos con HALF_UP."""
    return value.quantize(CENTS, rounding=ROUND_HALF_UP)


def _sale_id(session: int, number: int) -> str:
    """UUID determinístico de una venta del seed."""
    return str(uuid.uuid5(SEED_NAMESPACE, f"sale-{session}-{number}"))


def _seed_sale_ids() -> list[str]:
    """Todos los UUIDs posibles de ventas del seed."""
    return [
        _sale_id(s, n) for s in range(SESSIONS) for n in range(MAX_SALES_PER_SESSION)
    ]


def upgrade() -> None:
    """Inserta las sesiones cerradas con sus ventas, pagos y movimientos."""
    conn = op.get_bind()
    if _already_seeded(conn):
        return

    user_id = conn.execute(
        sa.text("SELECT id FROM users WHERE role = 'admin' AND is_active = 1 ORDER BY id LIMIT 1")
    ).scalar()
    methods = {
        row.code: row.id
        for row in conn.execute(sa.text("SELECT id, code FROM payment_methods WHERE is_active = 1"))
    }
    variants = [
        {
            "id": row.id,
            "unit": row.unit,
            "price": _money(row.current_cost * (1 + row.margin_percent / Decimal("100"))),
            "cost": _money(row.current_cost),
            "stock": Decimal(row.stock),
        }
        for row in conn.execute(
            sa.text(
                "SELECT id, unit, current_cost, margin_percent, stock "
                "FROM product_variants WHERE is_active = 1 ORDER BY id"
            )
        )
    ]
    if user_id is None or "CASH" not in methods or not variants:
        return

    rng = random.Random(RANDOM_SEED)
    today = datetime.now().date()
    for session in range(SESSIONS):
        day = today - timedelta(days=SESSIONS - session)
        _seed_session(conn, rng, session, day, user_id, methods, variants)


def _already_seeded(conn: sa.Connection) -> bool:
    """Indica si alguna venta del seed ya existe."""
    return (
        conn.execute(
            sa.text("SELECT 1 FROM sales WHERE id IN :ids LIMIT 1").bindparams(
                sa.bindparam("ids", expanding=True)
            ),
            {"ids": _seed_sale_ids()},
        ).first()
        is not None
    )


def _seed_session(
    conn: sa.Connection,
    rng: random.Random,
    session: int,
    day,
    user_id: int,
    methods: dict[str, int],
    variants: list[dict],
) -> None:
    """Crea una sesión cerrada completa (ventas, movimientos y arqueo).

    Args:
        conn: Conexión de la migración.
        rng: Generador aleatorio con semilla fija.
        session: Índice de la sesión (0..SESSIONS-1).
        day: Fecha de la sesión.
        user_id: Usuario que opera la caja.
        methods: Medios de pago activos por código.
        variants: Variantes activas con precio, costo y stock (se actualiza el stock).
    """
    opened_at = datetime.combine(day, OPEN_TIME)
    closed_at = datetime.combine(day, CLOSE_TIME)
    opening_amount = Decimal(rng.choice(OPENING_AMOUNTS))
    cash_close_id = conn.execute(
        sa.text(
            "INSERT INTO cash_closes (user_id, opened_at, opening_amount) "
            "VALUES (:user_id, :opened_at, :opening_amount)"
        ),
        {"user_id": user_id, "opened_at": opened_at, "opening_amount": opening_amount},
    ).lastrowid

    sales_count = rng.randint(8, MAX_SALES_PER_SESSION)
    cancelled_index = rng.randrange(sales_count) if rng.random() < 0.5 else None
    minutes = sorted(rng.sample(range(10, 12 * 60 + 50), sales_count))

    cash_sales = Decimal("0")
    revenue = Decimal("0")
    total_cost = Decimal("0")
    for number, minute in enumerate(minutes):
        timestamp = opened_at + timedelta(minutes=minute)
        lines = _pick_lines(rng, variants)
        if not lines:
            continue
        cancelled = number == cancelled_index
        sale_id = _sale_id(session, number)
        total, cost, cash = _insert_sale(
            conn, rng, sale_id, cash_close_id, timestamp, lines, methods, cancelled
        )
        if not cancelled:
            revenue += total
            total_cost += cost
            cash_sales += cash

    movements_total = Decimal("0")
    expenses = Decimal("0")
    for movement_type, amount, description in rng.sample(CASH_MOVEMENTS, rng.randint(1, 3)):
        value = Decimal(amount)
        movements_total += value
        if movement_type == "EXPENSE":
            expenses += -value
        conn.execute(
            sa.text(
                "INSERT INTO cash_movements "
                "(cash_close_id, movement_type, amount, description, created_at) "
                "VALUES (:cc, :type, :amount, :description, :created_at)"
            ),
            {
                "cc": cash_close_id,
                "type": movement_type,
                "amount": value,
                "description": description,
                "created_at": opened_at + timedelta(minutes=rng.randint(30, 12 * 60)),
            },
        )

    expected_cash = opening_amount + cash_sales + movements_total
    closing_amount = max(Decimal("0"), expected_cash + Decimal(rng.choice(CASH_DIFFERENCES)))
    conn.execute(
        sa.text(
            "UPDATE cash_closes SET closed_at = :closed_at, closing_amount = :closing, "
            "gross_profit_estimate = :gross, total_cost_estimate = :cost WHERE id = :id"
        ),
        {
            "closed_at": closed_at,
            "closing": _money(closing_amount),
            "gross": _money(revenue - total_cost),
            "cost": _money(total_cost),
            "id": cash_close_id,
        },
    )


def _pick_lines(rng: random.Random, variants: list[dict]) -> list[tuple[dict, Decimal]]:
    """Elige 1 a 4 variantes distintas con cantidades que no superen el stock.

    Descuenta el stock elegido del diccionario en memoria.
    """
    lines: list[tuple[dict, Decimal]] = []
    for variant in rng.sample(variants, min(len(variants), rng.randint(1, 4))):
        if variant["unit"] in FRACTIONAL_UNITS:
            quantity = Decimal(rng.choice(["0.250", "0.500", "0.150", "1.000"])).quantize(MILLIS)
        else:
            quantity = Decimal(rng.choice([1, 1, 1, 2, 2, 3])).quantize(MILLIS)
        if quantity > variant["stock"]:
            continue
        variant["stock"] -= quantity
        lines.append((variant, quantity))
    return lines


def _insert_sale(
    conn: sa.Connection,
    rng: random.Random,
    sale_id: str,
    cash_close_id: int,
    timestamp: datetime,
    lines: list[tuple[dict, Decimal]],
    methods: dict[str, int],
    cancelled: bool,
) -> tuple[Decimal, Decimal, Decimal]:
    """Inserta una venta con ítems, pagos y movimientos de stock.

    Returns:
        Tupla (total, costo de mercadería, monto pagado en efectivo).
    """
    total = sum((_money(v["price"] * q) for v, q in lines), Decimal("0"))
    cost = sum((v["cost"] * q for v, q in lines), Decimal("0"))

    conn.execute(
        sa.text(
            "INSERT INTO sales (id, cash_close_id, timestamp, total_amount, is_cancelled, cancelled_at) "
            "VALUES (:id, :cc, :ts, :total, :cancelled, :cancelled_at)"
        ),
        {
            "id": sale_id,
            "cc": cash_close_id,
            "ts": timestamp,
            "total": total,
            "cancelled": cancelled,
            "cancelled_at": timestamp + timedelta(minutes=2) if cancelled else None,
        },
    )
    for variant, quantity in lines:
        conn.execute(
            sa.text(
                "INSERT INTO sale_items (sale_id, variant_id, quantity, price_at_sale, cost_at_sale) "
                "VALUES (:sale_id, :variant_id, :qty, :price, :cost)"
            ),
            {
                "sale_id": sale_id,
                "variant_id": variant["id"],
                "qty": quantity,
                "price": variant["price"],
                "cost": variant["cost"],
            },
        )
        _stock_movement(conn, variant["id"], "SALE", -quantity, timestamp)
        if cancelled:
            variant["stock"] += quantity
            _stock_movement(conn, variant["id"], "SALE_CANCEL", quantity, timestamp + timedelta(minutes=2))

    payments = _split_payments(rng, total, methods)
    for code, amount in payments:
        conn.execute(
            sa.text(
                "INSERT INTO sale_payments (sale_id, payment_method_id, amount) "
                "VALUES (:sale_id, :method_id, :amount)"
            ),
            {"sale_id": sale_id, "method_id": methods[code], "amount": amount},
        )
    cash = sum((a for c, a in payments if c == "CASH"), Decimal("0"))
    return total, cost, cash


def _split_payments(
    rng: random.Random, total: Decimal, methods: dict[str, int]
) -> list[tuple[str, Decimal]]:
    """Reparte el total entre medios de pago (suma exacta, a veces mixto)."""
    others = [code for code in ("DEBIT", "TRANSFER") if code in methods]
    roll = rng.random()
    if not others or roll < 0.6:
        return [("CASH", total)]
    if roll < 0.85 or total < Decimal("1000"):
        return [(rng.choice(others), total)]
    cash_part = _money(total * Decimal(rng.choice(["0.3", "0.5", "0.7"])))
    return [("CASH", cash_part), (rng.choice(others), total - cash_part)]


def _stock_movement(
    conn: sa.Connection, variant_id: int, movement_type: str, delta: Decimal, created_at: datetime
) -> None:
    """Aplica el delta de stock y registra su ``stock_movement``."""
    conn.execute(
        sa.text("UPDATE product_variants SET stock = stock + :delta WHERE id = :id"),
        {"delta": delta, "id": variant_id},
    )
    conn.execute(
        sa.text(
            "INSERT INTO stock_movements (variant_id, movement_type, quantity_delta, note, created_at) "
            "VALUES (:variant_id, :type, :delta, :note, :created_at)"
        ),
        {
            "variant_id": variant_id,
            "type": movement_type,
            "delta": delta,
            "note": SEED_NOTE,
            "created_at": created_at,
        },
    )


def downgrade() -> None:
    """Elimina las sesiones del seed, sus ventas y movimientos, y repone el stock."""
    conn = op.get_bind()
    ids_param = sa.bindparam("ids", expanding=True)
    cash_close_ids = [
        row.cash_close_id
        for row in conn.execute(
            sa.text("SELECT DISTINCT cash_close_id FROM sales WHERE id IN :ids").bindparams(ids_param),
            {"ids": _seed_sale_ids()},
        )
    ]

    conn.execute(
        sa.text(
            "UPDATE product_variants v JOIN ("
            "  SELECT variant_id, SUM(quantity_delta) AS delta FROM stock_movements "
            "  WHERE note = :note GROUP BY variant_id"
            ") m ON m.variant_id = v.id SET v.stock = v.stock - m.delta"
        ),
        {"note": SEED_NOTE},
    )
    conn.execute(sa.text("DELETE FROM stock_movements WHERE note = :note"), {"note": SEED_NOTE})
    if not cash_close_ids:
        return

    sale_filter = "sale_id IN (SELECT id FROM sales WHERE cash_close_id IN :ids)"
    for statement in (
        f"DELETE FROM sale_payments WHERE {sale_filter}",
        f"DELETE FROM sale_items WHERE {sale_filter}",
        "DELETE FROM sales WHERE cash_close_id IN :ids",
        "DELETE FROM cash_movements WHERE cash_close_id IN :ids",
        "DELETE FROM cash_closes WHERE id IN :ids",
    ):
        conn.execute(sa.text(statement).bindparams(ids_param), {"ids": cash_close_ids})
