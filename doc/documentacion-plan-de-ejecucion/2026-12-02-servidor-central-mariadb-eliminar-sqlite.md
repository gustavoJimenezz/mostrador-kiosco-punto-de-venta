# Servidor central con MariaDB: eliminación de SQLite y sync EOD

**Fecha:** 2026-12-02
**Rama:** `refactor/desktop-to-web`

## Decisión

La versión web corre en un servidor central. MariaDB pasa a ser la **única** base de datos.
Se descarta el modelo híbrido (SQLite local por kiosco + sincronización de fin de día a MariaDB remoto).

**Motivos:** las cajas son navegadores contra un mismo backend, así que no hace falta base local ni sincronización.
SQLite limitaba a un solo worker (`StaticPool`), no tiene FullText y obligaba a mantener dos dialectos.

**Costo asumido:** sin conexión al servidor la caja no opera. Mitigación: conexión de respaldo (failover 4G).

## Cambios

| Archivo | Cambio |
|---|---|
| `src/infrastructure/persistence/sqlite_product_repository.py` | Eliminado. |
| `src/infrastructure/sync/` (`EodSync`) | Eliminado. |
| `src/infrastructure/database_launcher.py` + su test | Eliminados (arranque de `mysqld.exe` portable de la v1 desktop). |
| `src/infrastructure/persistence/database.py` | Se quita `create_sqlite_engine`. |
| `src/infrastructure/web/app.py` | `DATABASE_URL` obligatoria y validada (`_get_database_url`); siempre `create_mariadb_engine`. El log ya no muestra la contraseña. |
| `src/infrastructure/web/dependencies.py`, `routers/pos.py`, `routers/admin.py` | Usan `MariadbProductRepository`: la búsqueda por nombre vuelve a usar el índice FullText. |
| `src/infrastructure/web/routers/cash.py` | El cierre de caja ya no dispara la sync EOD. |
| `web_main.py` | Workers configurables con `POS_WORKERS` (default 1; con `POS_RELOAD=true` se fuerza 1). |
| `alembic/env.py` | Se quita `render_as_batch` para SQLite. |
| `pyproject.toml` / `poetry.lock` | Se quita `psutil` (solo lo usaba el launcher). |

## Notas

- Las migraciones existentes conservan sus ramas `if dialect == "sqlite"`: son inocuas en MariaDB y no se editan migraciones ya aplicadas. Las nuevas se escriben solo para MariaDB.
- La tabla `sync_log` solo existía en bases SQLite creadas por `EodSync`; no hay migración que la elimine.
- Bases SQLite existentes (`~/.local/share/kiosco-pos/pos.db`) no se migran automáticamente.

## Migraciones separadas del arranque

Antes, el `lifespan` de `app.py` ejecutaba `alembic upgrade head` y, si fallaba, seguía arrancando.
Con `POS_WORKERS > 1` cada worker migraba en paralelo.

Ahora:

- `_verify_schema_is_current(engine)` compara la revisión de `alembic_version` con el head de
  `alembic/versions`. Si no coinciden (migraciones pendientes o base vacía), la app no arranca y
  el error indica ejecutar `poetry run alembic upgrade head`.
- `alembic.ini` se resuelve con ruta absoluta desde `app.py`, independiente del directorio de trabajo.
- Flujo de despliegue: `poetry run alembic upgrade head` → `poetry run python3 web_main.py`.
- Tests: `tests/unit/infrastructure/test_web_app_startup.py` (validación de `DATABASE_URL` y del esquema, sin MariaDB).

## Prueba de punta a punta (MariaDB 10.11 en Docker)

Sobre una base temporal `kiosco_pos_e2e`, eliminada al terminar:

1. Arranque sin migrar → la app se detiene con "Esquema de base de datos desactualizado (actual: vacío...)".
2. `alembic upgrade head` → revisión `c1d2e3f4a5b6`, índice `ix_products_name_fulltext` creado.
3. Arranque con `POS_WORKERS=2` → ambos workers verifican el esquema y arrancan.
4. Login, apertura de caja, alta de productos, búsqueda por nombre (FullText) y por código, venta,
   rechazo por stock insuficiente, totales por medio de pago y cierre con ganancia: todo correcto.

## Logging en workers

Con `POS_WORKERS > 1`, uvicorn crea los workers como procesos nuevos que no heredaban la configuración
de logging de `web_main.py`, así que se perdían los logs INFO de la app.

- La configuración se movió a `src/infrastructure/web/logging_config.py` (`setup_logging`, idempotente).
- Se llama desde `web_main.main()` y desde `create_app()`, que corre dentro de cada worker.
- Se silencian los logs internos de Alembic (`WARNING`).
- El mensaje de arranque ya no muestra un puerto fijo `8000`.

**Limitación:** todos los workers escriben en el mismo `pos.log` con `TimedRotatingFileHandler`, que no
es seguro entre procesos en la rotación de medianoche. En producción conviene loguear a stderr y dejar
la rotación al gestor de procesos (systemd/journald o Docker).

## Venta solo con caja abierta (arqueo asignado por el servidor)

Antes, `POST /api/sales` aceptaba un `cash_close_id` opcional enviado por el cliente: una venta sin ese
campo (o con un ID viejo) se guardaba sin caja o en una caja cerrada y no aparecía en el arqueo.

Ahora la regla "no se vende sin caja abierta" vive en el caso de uso:

| Archivo | Cambio |
|---|---|
| `src/domain/ports/cash_repository.py` | `get_open(lock=False)`: con `lock=True` reserva el arqueo hasta el fin de la transacción. |
| `src/infrastructure/persistence/mariadb_cash_repository.py` | `lock=True` emite `SELECT ... FOR UPDATE`. |
| `src/application/use_cases/process_sale.py` | Recibe `cash_repo`; obtiene el arqueo abierto con bloqueo y lanza `NoOpenCashCloseError` si no hay. Ya no acepta `cash_close_id`. |
| `src/infrastructure/web/routers/pos.py` | `SaleRequest` sin `cash_close_id` (si un cliente viejo lo envía, se ignora). Sin caja abierta → **409 Conflict**. |
| `src/infrastructure/web/routers/cash.py` | El cierre obtiene el arqueo con bloqueo antes de calcular la ganancia. |
| `frontend/src/pages/POS.tsx`, `frontend/src/App.tsx` | Se deja de enviar `cash_close_id`; `POS` ya no recibe la prop `cashCloseId`. |

**Concurrencia:** venta y cierre bloquean la misma fila. Si el cierre llega durante una venta, espera a
que la venta confirme y la incluye en sus totales. Si la venta llega durante un cierre, espera y, al
continuar, ya no encuentra caja abierta → 409.

**Verificado contra MariaDB:** venta sin caja → 409; venta sin `cash_close_id` → vinculada a la caja
abierta; venta con `cash_close_id=999` → ignorado y vinculada a la abierta; venta tras el cierre → 409.
Prueba con dos transacciones concurrentes: la segunda espera ~1,7 s hasta el commit de la primera y, si
la primera cerró la caja, no la encuentra.
