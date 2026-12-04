"""Adaptadores MariaDB del catálogo: ``ProductRepository`` y ``VariantRepository``.

- ``MariadbProductRepository`` persiste el agregado ``Product`` (ficha +
  variantes) vía ORM imperativo y registra ``price_history`` cuando cambia el
  costo de una variante existente.
- ``MariadbVariantRepository`` resuelve las consultas del POS sobre variantes
  activas (código de barras, FULLTEXT por nombre, stock crítico).

Ninguno hace commit: la transacción la confirma el caller.
Prerequisito: ``configure_mappings()`` invocado al arrancar.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import inspect, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend_trade_manager.domain.models.product import Product, ProductVariant
from backend_trade_manager.domain.ports.product_repository import (
    ProductRepository,
    VariantRepository,
    VariantView,
)
from backend_trade_manager.infrastructure.persistence.tables import price_history_table

_SEARCH_LIMIT = 50


class MariadbProductRepository:
    """Implementación de ``ProductRepository`` sobre MariaDB.

    Args:
        session: Sesión SQLAlchemy activa (el caller hace commit/rollback).
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, product_id: int) -> Optional[Product]:
        """Busca un producto (con variantes) por PK.

        Args:
            product_id: PK del producto.

        Returns:
            Product o None.
        """
        return self._session.get(Product, product_id)

    def save(self, product: Product) -> Product:
        """Persiste el producto y sus variantes; registra cambios de costo.

        Args:
            product: Agregado a persistir.

        Returns:
            Product con ids asignados.

        Raises:
            ValueError: Si un código de barras ya está en uso o la categoría no existe.
        """
        product.validate_has_variants()
        history = [
            entry
            for variant in product.variants
            if (entry := self._cost_change(variant)) is not None
        ]
        self._flush(product)
        if history:
            self._session.execute(price_history_table.insert(), history)
        return product

    def save_variant(self, variant: ProductVariant) -> ProductVariant:
        """Persiste una variante suelta; registra cambio de costo si corresponde.

        Args:
            variant: Variante con ``product_id`` asignado.

        Returns:
            Variante con id asignado.

        Raises:
            ValueError: Si el código de barras ya está en uso.
        """
        if variant.product_id is None:
            raise ValueError("La variante debe pertenecer a un producto.")
        entry = self._cost_change(variant)
        self._flush(variant)
        if entry is not None:
            self._session.execute(price_history_table.insert().values(**entry))
        return variant

    def _flush(self, obj: object) -> None:
        """Agrega el objeto a la sesión y hace flush traduciendo errores de integridad.

        Args:
            obj: Entidad mapeada.

        Raises:
            ValueError: Ante violación de UNIQUE/FK.
        """
        try:
            self._session.add(obj)
            self._session.flush()
        except IntegrityError as exc:
            self._session.rollback()
            raise ValueError(
                "No se pudo guardar: código de barras duplicado o referencia inexistente."
            ) from exc

    @staticmethod
    def _cost_change(variant: ProductVariant) -> Optional[dict]:
        """Detecta si una variante persistida cambió su ``current_cost``.

        Usa el historial de atributos del ORM (valor cargado vs. actual).

        Args:
            variant: Variante a inspeccionar.

        Returns:
            Fila para ``price_history`` o None si no hubo cambio.
        """
        state = inspect(variant)
        if not state.persistent:
            return None
        hist = state.attrs.current_cost.history
        if not hist.deleted:
            return None
        old_cost = Decimal(str(hist.deleted[0]))
        new_cost = Decimal(str(variant.current_cost))
        if old_cost == new_cost:
            return None
        return {
            "variant_id": variant.id,
            "old_cost": old_cost,
            "new_cost": new_cost,
            "updated_at": datetime.now(),
        }

    def get_variants_by_barcodes(self, barcodes: list[str]) -> dict[str, ProductVariant]:
        """Carga en lote variantes por código de barras (una query por bloque).

        Args:
            barcodes: Códigos a buscar.

        Returns:
            ``{barcode: ProductVariant}``.
        """
        result: dict[str, ProductVariant] = {}
        unique = list(dict.fromkeys(b for b in barcodes if b))
        for start in range(0, len(unique), 1000):
            chunk = unique[start : start + 1000]
            stmt = select(ProductVariant).where(ProductVariant.barcode.in_(chunk))
            for variant in self._session.execute(stmt).scalars().all():
                result[variant.barcode] = variant
        return result

    def list_all(self, include_inactive: bool = False) -> list[Product]:
        """Lista productos ordenados por nombre.

        Args:
            include_inactive: Si True, incluye productos dados de baja.

        Returns:
            Lista de Product.
        """
        stmt = select(Product).order_by(Product.name)
        if not include_inactive:
            stmt = stmt.where(Product.is_active.is_(True))
        return list(self._session.execute(stmt).scalars().all())


class MariadbVariantRepository:
    """Implementación de ``VariantRepository`` sobre MariaDB.

    Args:
        session: Sesión SQLAlchemy activa.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def _base_query(self, only_active: bool = True):
        """SELECT de variante + datos del producto padre.

        Args:
            only_active: Si True, filtra variante y producto activos.

        Returns:
            Statement SQLAlchemy.
        """
        stmt = select(ProductVariant, Product.name, Product.category_id).join(
            Product, ProductVariant.product_id == Product.id
        )
        if only_active:
            stmt = stmt.where(
                ProductVariant.is_active.is_(True), Product.is_active.is_(True)
            )
        return stmt

    def _fetch(self, stmt) -> list[VariantView]:
        """Ejecuta el statement y construye ``VariantView``.

        Args:
            stmt: Statement de ``_base_query``.

        Returns:
            Lista de VariantView.
        """
        return [
            VariantView(variant=row[0], product_name=row[1], category_id=row[2])
            for row in self._session.execute(stmt).all()
        ]

    def get_by_id(self, variant_id: int, lock: bool = False) -> Optional[VariantView]:
        """Busca una variante por PK (activa o no).

        Args:
            variant_id: PK.
            lock: Si True, ``SELECT ... FOR UPDATE`` sobre la variante.

        Returns:
            VariantView o None.
        """
        stmt = self._base_query(only_active=False).where(ProductVariant.id == variant_id)
        if lock:
            stmt = stmt.with_for_update(of=ProductVariant)
        rows = self._fetch(stmt)
        return rows[0] if rows else None

    def get_by_barcode(self, barcode: str) -> Optional[VariantView]:
        """Busca una variante activa por código de barras exacto.

        Args:
            barcode: Código.

        Returns:
            VariantView o None.
        """
        rows = self._fetch(self._base_query().where(ProductVariant.barcode == barcode))
        return rows[0] if rows else None

    @staticmethod
    def _build_fulltext_query(query: str) -> str:
        """Convierte el texto en expresión BOOLEAN MODE (``+tok*``).

        Args:
            query: Texto ingresado.

        Returns:
            Expresión. Ej: "coca cola" → "+coca* +cola*".
        """
        return " ".join(f"+{tok}*" for tok in query.strip().split() if tok)

    def search_by_name(self, query: str) -> list[VariantView]:
        """Busca por nombre de producto (FULLTEXT) o presentación (LIKE).

        Estrategia: query >= 3 caracteres usa ``MATCH(products.name)``; si no
        hay resultados o el query es corto, cae a LIKE sobre nombre y label.

        Args:
            query: Texto parcial.

        Returns:
            Hasta 50 variantes ordenadas por nombre.
        """
        query = query.strip()
        if not query:
            return []
        order = (Product.name, ProductVariant.label)
        if len(query) >= 3:
            fulltext = text(
                "MATCH(products.name) AGAINST(:ft_query IN BOOLEAN MODE)"
            ).bindparams(ft_query=self._build_fulltext_query(query))
            results = self._fetch(
                self._base_query().where(fulltext).order_by(*order).limit(_SEARCH_LIMIT)
            )
            if results:
                return results
        pattern = f"%{query}%"
        return self._fetch(
            self._base_query()
            .where(or_(Product.name.ilike(pattern), ProductVariant.label.ilike(pattern)))
            .order_by(*order)
            .limit(_SEARCH_LIMIT)
        )

    def search_by_barcode(self, query: str) -> list[VariantView]:
        """Busca por coincidencia parcial de código de barras.

        Args:
            query: Dígitos parciales.

        Returns:
            Hasta 50 variantes.
        """
        return self._fetch(
            self._base_query()
            .where(ProductVariant.barcode.contains(query.strip()))
            .order_by(ProductVariant.barcode)
            .limit(_SEARCH_LIMIT)
        )

    def list_low_stock(self) -> list[VariantView]:
        """Lista variantes activas con ``stock <= min_stock``.

        Returns:
            Variantes en nivel crítico ordenadas por nombre.
        """
        return self._fetch(
            self._base_query()
            .where(ProductVariant.stock <= ProductVariant.min_stock)
            .order_by(Product.name, ProductVariant.label)
        )


# Verificación estática de los protocolos.
_p: ProductRepository = MariadbProductRepository.__new__(MariadbProductRepository)
_v: VariantRepository = MariadbVariantRepository.__new__(MariadbVariantRepository)
