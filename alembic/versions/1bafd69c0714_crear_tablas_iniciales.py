"""
Crear tablas iniciales del sistema POS.

Crea las 5 tablas del esquema siguiendo el orden de dependencias:
1. cash_closes: arqueo de caja diario (sin FKs)
2. products: catálogo de productos con índice en barcode y FullText en name
3. sales: cabecera de ventas (UUID como PK CHAR(36))
4. sale_items: detalle de venta con price_at_sale inmutable
5. price_history: historial de cambios de costo (radar de inflación ARS)

Razones de diseño:
- UUID en sales: permite generar IDs offline desde el cliente sin colisiones
- price_at_sale inmutable: preserva el precio histórico aunque el producto cambie
- price_history: permite análisis de inflación y cálculo de márgenes reales

Revision ID: 1bafd69c0714
Revises: 
Create Date: 2026-03-10
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# ============================================================================
# CONFIGURACIÓN DE MIGRACIÓN
# ============================================================================

revision: str = "1bafd69c0714"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Configuración común de tablas para MySQL/MariaDB
# Se usa utf8mb4 para soporte completo de Unicode (emojis, caracteres especiales)
_MYSQL_CONFIG = {
    "mysql_engine": "InnoDB",        # Soporte de transacciones y FKs
    "mysql_charset": "utf8mb4",      # Unicode completo (4 bytes)
    "mysql_collate": "utf8mb4_unicode_ci",  # Comparaciones case-insensitive
}


# ============================================================================
# FUNCIONES AUXILIARES PRIVADAS (creación de tablas)
# ============================================================================

def _create_cash_closes_table() -> None:
    """
    Crea la tabla de arqueo de caja diario.
    
    Esta tabla registra los periodos de caja (apertura/cierre) y acumula
    los totales por método de pago. No tiene FKs salientes para permitir
    su creación independiente.
    """
    op.create_table(
        "cash_closes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("opened_at", sa.DateTime(), nullable=False),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
        sa.Column("opening_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("closing_amount", sa.Numeric(12, 2), nullable=True),
        sa.Column(
            "total_sales_cash",
            sa.Numeric(12, 2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column(
            "total_sales_debit",
            sa.Numeric(12, 2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column(
            "total_sales_transfer",
            sa.Numeric(12, 2),
            nullable=False,
            server_default="0.00",
        ),
        **_MYSQL_CONFIG,
    )


def _create_products_table() -> None:
    """
    Crea la tabla de catálogo de productos.
    
    Incluye:
    - Índice B-Tree en barcode para búsquedas exactas rápidas (unique)
    - Índice FullText en name para búsquedas por texto (solo MySQL/MariaDB)
    
    El FullText se omite en SQLite porque no es soportado nativamente,
    el repositorio usa ILIKE como fallback en ese caso.
    """
    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("barcode", sa.String(50), nullable=False),
        sa.Column("name", sa.String(250), nullable=False),
        sa.Column("current_cost", sa.Numeric(12, 2), nullable=False),
        sa.Column("margin_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("stock", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("min_stock", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.UniqueConstraint("barcode", name="uq_products_barcode"),
        **_MYSQL_CONFIG,
    )
    
    # Índice para búsquedas exactas por código de barras (muy frecuente)
    op.create_index("ix_products_barcode", "products", ["barcode"])
    
    # FullText index solo en MySQL/MariaDB para búsqueda semántica
    # En SQLite se usa el método ILIKE como fallback (ver SqliteProductRepository)
    if op.get_bind().dialect.name != "sqlite":
        op.execute("CREATE FULLTEXT INDEX ix_products_name_fulltext ON products(name)")


def _create_sales_table() -> None:
    """
    Crea la tabla de cabecera de ventas.
    
    Características clave:
    - ID como CHAR(36) para almacenar UUIDs generados offline
    - Enum para método de pago (restringe valores válidos)
    - FK a cash_closes con ON DELETE SET NULL para preservar ventas históricas
      incluso si se elimina el arqueo (auditoría)
    
    La decisión de usar UUID en lugar de AUTO_INCREMENT permite:
    - Generación de IDs en el cliente sin consultar la BD
    - Sincronización offline-first en el POS móvil
    """
    op.create_table(
        "sales",
        sa.Column("id", sa.CHAR(36), primary_key=True),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column(
            "payment_method",
            sa.Enum("EFECTIVO", "DEBITO", "TRANSFERENCIA", name="payment_method_enum"),
            nullable=False,
        ),
        sa.Column(
            "cash_close_id",
            sa.Integer(),
            sa.ForeignKey("cash_closes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        **_MYSQL_CONFIG,
    )
    
    # Índices para consultas comunes (reportes por fecha y por arqueo)
    op.create_index("ix_sales_timestamp", "sales", ["timestamp"])
    op.create_index("ix_sales_cash_close_id", "sales", ["cash_close_id"])


def _create_sale_items_table() -> None:
    """
    Crea la tabla de detalle de ventas (ítems vendidos).
    
    Diseño crítico:
    - price_at_sale es INMUTABLE: guarda el precio vigente al momento de la venta
    - FK a sales con ON DELETE CASCADE: si se anula una venta, se eliminan sus items
    - FK a products con ON DELETE RESTRICT: previene eliminar productos con historial
    
    price_at_sale NO debe actualizarse nunca, incluso si el precio del producto
    cambia posteriormente. Esto es fundamental para:
    - Informes financieros precisos (margen real)
    - Facturación histórica consistente
    """
    op.create_table(
        "sale_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "sale_id",
            sa.CHAR(36),
            sa.ForeignKey("sales.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "product_id",
            sa.Integer(),
            sa.ForeignKey("products.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("price_at_sale", sa.Numeric(12, 2), nullable=False),
        **_MYSQL_CONFIG,
    )
    
    # Índice para consultar rápidamente los items de una venta
    op.create_index("ix_sale_items_sale_id", "sale_items", ["sale_id"])


def _create_price_history_table() -> None:
    """
    Crea la tabla de historial de cambios de costo.
    
    Registro inmutable de todos los cambios de costo de productos.
    
    Propósito:
    - Radar de inflación ARS: permite calcular incrementos porcentuales
    - Análisis de márgenes históricos
    - Auditoría de precios y decisiones de negocio
    
    ON DELETE CASCADE: si se elimina un producto, su historial también
    (no tiene sentido mantener historial de un producto inexistente)
    """
    op.create_table(
        "price_history",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "product_id",
            sa.Integer(),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("old_cost", sa.Numeric(12, 2), nullable=False),
        sa.Column("new_cost", sa.Numeric(12, 2), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        **_MYSQL_CONFIG,
    )
    
    # Índice para consultas por producto (muy frecuente)
    op.create_index("ix_price_history_product_id", "price_history", ["product_id"])


# ============================================================================
# FUNCIONES PÚBLICAS DE MIGRACIÓN (Alembic)
# ============================================================================

def upgrade() -> None:
    """
    Crea todas las tablas en orden de dependencias.
    
    El orden es crítico para respetar las relaciones de FK:
    1. Tablas sin FKs (cash_closes)
    2. Tablas referenciadas por FKs (products)
    3. Tablas que referencian a las anteriores (sales, sale_items, price_history)
    
    Este orden garantiza que al crear cada tabla, las tablas referenciadas
    ya existan, evitando errores de integridad referencial.
    """
    _create_cash_closes_table()
    _create_products_table()
    _create_sales_table()
    _create_sale_items_table()
    _create_price_history_table()


def downgrade() -> None:
    """
    Elimina todas las tablas en orden inverso (respetando FKs).
    
    El orden inverso es necesario para no violar restricciones de FK:
    - Primero eliminar tablas con FKs (hijas)
    - Luego eliminar tablas referenciadas (padres)
    
    Este orden evita errores como "Cannot delete or update a parent row".
    """
    op.drop_table("price_history")   # Hijas de products
    op.drop_table("sale_items")      # Hijas de sales y products
    op.drop_table("sales")           # Hijas de cash_closes
    op.drop_table("products")        # Padre de sale_items y price_history
    op.drop_table("cash_closes")     # Padre de sales