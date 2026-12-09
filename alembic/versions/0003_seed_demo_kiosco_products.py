"""Seed de PRUEBA: catálogo de kiosco para desarrollo.

⚠️  SOLO DE PRUEBA. Estos datos son ficticios y existen únicamente para probar
el frontend y la API en desarrollo. NO aplicar en una base de producción:
antes de desplegar, eliminar este archivo o hacer ``alembic downgrade 0002_seed_admin``
sobre una base sin ventas de estos productos.

Contenido:
- 8 categorías de kiosco (Bebidas, Golosinas, Chocolates, Galletitas, Snacks,
  Lácteos, Almacén, Varios).
- 28 productos genéricos (sin marcas), una variante "Estándar" cada uno.
- Códigos EAN-13 con prefijo 200 (rango de uso interno, no colisiona con
  productos reales). El producto vendido por peso (KG) no tiene código.
- Un producto queda con stock por debajo del mínimo para probar la alerta.
- El stock inicial se registra también como ``stock_movements`` RESTOCK.

Idempotente: omite categorías y variantes (por código de barras o nombre) que
ya existan.

Revision ID: 0003_seed_demo_kiosco
Revises: 0002_seed_admin
Create Date: 2026-12-09 00:00:00.000000
"""

from datetime import datetime
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_seed_demo_kiosco"
down_revision: Union[str, Sequence[str], None] = "0002_seed_admin"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SEED_NOTE = "Seed de prueba (0003_seed_demo_kiosco)"

CATEGORIES = [
    "Bebidas",
    "Golosinas",
    "Chocolates",
    "Galletitas",
    "Snacks",
    "Lácteos",
    "Almacén",
    "Varios",
]

# (categoría, nombre, unidad, costo, margen %, stock, stock mínimo)
PRODUCTS: list[tuple[str, str, str, str, str, str, str]] = [
    ("Bebidas", "Gaseosa cola 500 ml", "UN", "950.00", "45", "48", "12"),
    ("Bebidas", "Gaseosa lima-limón 500 ml", "UN", "900.00", "45", "36", "12"),
    ("Bebidas", "Agua mineral sin gas 500 ml", "UN", "550.00", "50", "60", "12"),
    ("Bebidas", "Agua saborizada pomelo 500 ml", "UN", "700.00", "45", "24", "6"),
    ("Bebidas", "Jugo de naranja 1 L", "UN", "1400.00", "40", "12", "4"),
    ("Bebidas", "Bebida energizante 473 ml", "UN", "1600.00", "40", "18", "6"),
    ("Bebidas", "Cerveza rubia lata 473 ml", "UN", "1300.00", "40", "24", "6"),
    ("Golosinas", "Alfajor triple chocolate", "UN", "850.00", "50", "40", "10"),
    ("Golosinas", "Alfajor simple dulce de leche", "UN", "500.00", "50", "40", "10"),
    ("Golosinas", "Chicles de menta x5", "UN", "350.00", "60", "50", "10"),
    ("Golosinas", "Pastillas de menta", "UN", "400.00", "60", "30", "10"),
    ("Golosinas", "Turrón de maní", "UN", "250.00", "60", "50", "10"),
    ("Golosinas", "Caramelos masticables frutales (sueltos)", "KG", "6500.00", "55", "3.500", "1.000"),
    ("Chocolates", "Chocolate con leche 100 g", "UN", "1800.00", "40", "20", "5"),
    ("Chocolates", "Chocolate con almendras 50 g", "UN", "1200.00", "40", "20", "5"),
    ("Chocolates", "Bombón de chocolate", "UN", "300.00", "55", "60", "12"),
    ("Galletitas", "Galletitas de agua 200 g", "UN", "750.00", "35", "24", "6"),
    ("Galletitas", "Galletitas dulces rellenas 118 g", "UN", "800.00", "40", "24", "6"),
    ("Galletitas", "Galletitas de chocolate 170 g", "UN", "1100.00", "40", "18", "6"),
    ("Snacks", "Papas fritas clásicas 80 g", "UN", "1300.00", "40", "20", "6"),
    ("Snacks", "Maní salado 120 g", "UN", "900.00", "45", "20", "6"),
    ("Snacks", "Palitos salados 100 g", "UN", "800.00", "45", "20", "6"),
    ("Lácteos", "Leche entera 1 L", "UN", "1150.00", "25", "12", "6"),
    ("Lácteos", "Yogur bebible frutilla 900 g", "UN", "1900.00", "30", "8", "4"),
    ("Almacén", "Yerba mate 500 g", "UN", "2300.00", "30", "12", "4"),
    ("Almacén", "Azúcar 1 kg", "UN", "1100.00", "25", "10", "4"),
    ("Varios", "Pilas AA x2", "UN", "2200.00", "45", "2", "5"),
    ("Varios", "Encendedor", "UN", "600.00", "60", "25", "5"),
]


def _ean13(index: int) -> str:
    """Genera un EAN-13 de uso interno (prefijo 200) con dígito verificador.

    Args:
        index: Número correlativo del producto (1..99999).

    Returns:
        Código EAN-13 de 13 dígitos.
    """
    body = f"2000000{index:05d}"
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(body))
    return body + str((10 - total % 10) % 10)


def _seed_barcodes() -> list[str]:
    """Códigos asignados por este seed (excluye productos sin código)."""
    return [_ean13(i) for i, p in enumerate(PRODUCTS, start=1) if p[2] != "KG"]


def upgrade() -> None:
    """Inserta categorías, productos, variantes y el movimiento de stock inicial."""
    conn = op.get_bind()
    now = datetime.now()

    for name in CATEGORIES:
        conn.execute(
            sa.text("INSERT IGNORE INTO categories (name, is_active) VALUES (:name, 1)"),
            {"name": name},
        )
    category_ids = {
        row.name: row.id
        for row in conn.execute(
            sa.text("SELECT id, name FROM categories WHERE name IN :names").bindparams(
                sa.bindparam("names", expanding=True)
            ),
            {"names": CATEGORIES},
        )
    }

    for index, (category, name, unit, cost, margin, stock, min_stock) in enumerate(
        PRODUCTS, start=1
    ):
        barcode = None if unit == "KG" else _ean13(index)
        if _variant_exists(conn, name, barcode):
            continue

        product_id = conn.execute(
            sa.text(
                "INSERT INTO products (name, category_id, is_active) "
                "VALUES (:name, :category_id, 1)"
            ),
            {"name": name, "category_id": category_ids[category]},
        ).lastrowid
        variant_id = conn.execute(
            sa.text(
                "INSERT INTO product_variants "
                "(product_id, label, barcode, unit, current_cost, margin_percent, "
                " stock, min_stock, is_active) "
                "VALUES (:product_id, 'Estándar', :barcode, :unit, :cost, :margin, "
                " :stock, :min_stock, 1)"
            ),
            {
                "product_id": product_id,
                "barcode": barcode,
                "unit": unit,
                "cost": cost,
                "margin": margin,
                "stock": stock,
                "min_stock": min_stock,
            },
        ).lastrowid
        conn.execute(
            sa.text(
                "INSERT INTO stock_movements "
                "(variant_id, movement_type, quantity_delta, note, created_at) "
                "VALUES (:variant_id, 'RESTOCK', :qty, :note, :now)"
            ),
            {"variant_id": variant_id, "qty": stock, "note": SEED_NOTE, "now": now},
        )


def _variant_exists(conn: sa.Connection, name: str, barcode: str | None) -> bool:
    """Indica si el producto del seed ya fue cargado (por código o, sin código, por nombre)."""
    if barcode is not None:
        query = sa.text("SELECT 1 FROM product_variants WHERE barcode = :barcode LIMIT 1")
        params = {"barcode": barcode}
    else:
        query = sa.text("SELECT 1 FROM products WHERE name = :name LIMIT 1")
        params = {"name": name}
    return conn.execute(query, params).first() is not None


def downgrade() -> None:
    """Elimina los productos del seed que no tengan ventas, y las categorías que queden vacías.

    Las variantes con ``sale_items`` se conservan (FK ``RESTRICT`` de historial).
    """
    conn = op.get_bind()
    names = [p[1] for p in PRODUCTS]

    variant_ids = [
        row.id
        for row in conn.execute(
            sa.text(
                "SELECT v.id FROM product_variants v JOIN products p ON p.id = v.product_id "
                "WHERE (v.barcode IN :barcodes OR (v.barcode IS NULL AND p.name IN :names)) "
                "AND NOT EXISTS (SELECT 1 FROM sale_items si WHERE si.variant_id = v.id)"
            ).bindparams(
                sa.bindparam("barcodes", expanding=True),
                sa.bindparam("names", expanding=True),
            ),
            {"barcodes": _seed_barcodes(), "names": names},
        )
    ]
    if variant_ids:
        ids_param = sa.bindparam("ids", expanding=True)
        for table in ("stock_movements", "price_history"):
            conn.execute(
                sa.text(f"DELETE FROM {table} WHERE variant_id IN :ids").bindparams(ids_param),
                {"ids": variant_ids},
            )
        conn.execute(
            sa.text("DELETE FROM product_variants WHERE id IN :ids").bindparams(ids_param),
            {"ids": variant_ids},
        )

    conn.execute(
        sa.text(
            "DELETE FROM products WHERE name IN :names "
            "AND NOT EXISTS (SELECT 1 FROM product_variants v WHERE v.product_id = products.id)"
        ).bindparams(sa.bindparam("names", expanding=True)),
        {"names": names},
    )
    conn.execute(
        sa.text(
            "DELETE FROM categories WHERE name IN :names "
            "AND NOT EXISTS (SELECT 1 FROM products p WHERE p.category_id = categories.id)"
        ).bindparams(sa.bindparam("names", expanding=True)),
        {"names": CATEGORIES},
    )
