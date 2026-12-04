# Cambios pendientes

## 1. Desacoplar routers de los repositorios concretos (tipar con puertos)

**Estado:** Pendiente
**Prioridad:** Media (no rompe funcionalidad; es deuda de arquitectura)

### Contexto

En arquitectura hexagonal, los adaptadores de entrada (routers FastAPI) deben depender
de los **puertos** (`backend_trade_manager/domain/ports/`), no de las implementaciones concretas.
`backend_trade_manager/infrastructure/web/dependencies.py` debe ser el **único** lugar que nombra clases
concretas (`MariadbProductRepository`, `MariadbSaleRepository`, etc.).

Durante la migración desktop → web los routers quedaron tipados con las clases concretas
(en su momento `SqliteProductRepository`, hoy `MariadbProductRepository`).

### Problema actual

Cambiar una implementación (ej. reemplazar el repositorio de productos) obliga a
modificar `dependencies.py` **y además** los imports y anotaciones de cada router.

| Archivo | Clases concretas referenciadas |
|---|---|
| `backend_trade_manager/infrastructure/web/dependencies.py:15-27, 98-120` | Todas (imports + tipos de retorno) |
| `backend_trade_manager/infrastructure/web/routers/pos.py:24-25, 82, 116, 143, 172-173, 237` | `MariadbProductRepository`, `MariadbSaleRepository` |
| `backend_trade_manager/infrastructure/web/routers/admin.py:27-30, 145-337` | `MariadbProductRepository`, `MariaDbCategoryRepository`, `MariadbSaleRepository`, `MariadbUserRepository` |
| `backend_trade_manager/infrastructure/web/routers/cash.py:26, 78-357` | `MariadbCashRepository` |
| `backend_trade_manager/infrastructure/web/routers/auth.py:21, 44, 60, 99` | `MariadbUserRepository` |
| `backend_trade_manager/infrastructure/web/routers/import_.py:25, 126` | `MariaDbCategoryRepository` |

### Cambio propuesto

1. En `dependencies.py`: mantener las clases concretas en el `return`, pero tipar el
   retorno con el puerto.

   ```python
   from backend_trade_manager.domain.ports.product_repository import ProductRepository

   def get_product_repo(session: Session = Depends(get_session)) -> ProductRepository:
       return MariadbProductRepository(session)  # única línea a cambiar si se reemplaza el adaptador
   ```

2. En cada router: eliminar los imports de `backend_trade_manager.infrastructure.persistence.*` y tipar
   los parámetros con el puerto.

   ```python
   product_repo: ProductRepository = Depends(get_product_repo)
   ```

### Bloqueante a resolver antes: los puertos están incompletos

Los repositorios concretos exponen métodos que **no están declarados** en su puerto.
Si los routers los usan, tipar con el puerto generará errores de tipo (mypy/IDE).

| Clase concreta | Métodos fuera del puerto |
|---|---|
| `MariadbSaleRepository` (puertos: `SaleRepository`, `SaleQueryRepository`) | `cancel_sale`, `get_sale_items_with_names` |
| `MariadbCashRepository` (puertos: `CashCloseRepository`, `CashMovementRepository`) | `list_movements`, `save_movement`, `list_by_date_range`, `get_sales_totals_for_session`, `get_profit_data_for_session`, `get_movements_totals_by_close_ids`, `get_sales_totals_for_date` |

Hay dos opciones:

- **A) Ampliar los puertos existentes** con los métodos que usan los routers. Es simple,
  pero puede inflar los Protocols.
- **B) Crear puertos de consulta específicos** (ej. `CashReportQueryRepository`), en la
  línea de lo que ya existe con `SaleQueryRepository`. Es más limpio y respeta ISP.

Antes de aplicar el cambio hay que decidir entre A y B.

### Observaciones secundarias

- `MariadbCashRepository` define `save` dos veces (líneas 63 y 134). La segunda
  sobreescribe a la primera (despacha por tipo), por lo que la primera es código muerto.
  Conviene eliminarla al hacer este cambio.
- `backend_trade_manager/domain/ports/repositories.py` solo re-exporta `ProductRepository` "por
  compatibilidad". Hay que evaluar si sigue siendo necesario.
- Routers como `pos.py:93` instancian el caso de uso inline
  (`GetProductByCode(product_repo)`). Como mejora futura, se pueden agregar factories de
  casos de uso en `dependencies.py` (`get_get_product_by_code_uc`) para que el router no
  arme nada.

### Criterio de aceptación

- [ ] Ningún archivo en `backend_trade_manager/infrastructure/web/routers/` importa de `backend_trade_manager.infrastructure.persistence`.
- [ ] `dependencies.py` es el único archivo web que referencia clases concretas.
- [ ] Todos los métodos usados por los routers están declarados en algún puerto.
- [ ] `poetry run pytest` pasa sin regresiones.

---

## 2. Corregir typo en `README_ESTRUCTURE_BACKEND.md`

**Estado:** Pendiente

`### backend_trade_manager/infractucture` y `##### backend_trade_manager/infractucture/web/dependencies.py` deberían decir `infrastructure`.
