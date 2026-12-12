# Ganancia diaria y tipos de movimiento de caja

Se agregó el cálculo de la ganancia neta del día y un reporte de ganancia por fecha. El objetivo es saber cuánto se ganó realmente, separando los gastos del comercio de los retiros del dueño.

## Cambios realizados

Cada movimiento manual de caja indica ahora su tipo: ingreso (`INCOME`), gasto (`EXPENSE`), retiro del dueño (`WITHDRAWAL`) o pago a proveedor (`SUPPLIER_PAYMENT`). El monto sigue llevando signo: positivo para el ingreso y negativo para el resto. El servidor rechaza un monto cuyo signo no coincide con el tipo. Todos los tipos siguen contando para el efectivo esperado del arqueo.

Solo los gastos reducen la ganancia. Un retiro no es una pérdida. Un pago a proveedor tampoco, porque esa mercadería ya entra como costo cuando se vende. Con esto, la consulta de rentabilidad, el cierre y el historial de cajas informan los gastos (`expenses_total`) y la ganancia neta (`net_profit`), además de la ganancia bruta que ya existía. En el historial, la ganancia bruta es la que se guardó al cerrar la caja, así que no cambia si después se anula una venta.

El nuevo endpoint `GET /api/reports/profit?start=&end=` muestra la ganancia de cada día del rango y el total del período. Agrupa las ventas por fecha de venta y los gastos por fecha del movimiento, sin importar a qué caja pertenecen. Así, una caja que cierra pasada la medianoche o dos cajas en el mismo día no alteran el resultado. El rango máximo es de 366 días.

La migración `0004_cash_movement_type` agrega el tipo a los movimientos existentes. A los positivos les asigna `INCOME` y a los negativos `EXPENSE`, un criterio conservador que no infla la ganancia. Esta migración depende del seed de prueba `0003`. Si ese seed se elimina antes de producción, hay que apuntar `0004` a `0001_generic`.

## Archivos afectados

En el dominio, `cash_movement.py` define los tipos de movimiento y valida el signo. El archivo nuevo `profit.py` calcula la ganancia bruta, la neta y el margen. Los puertos están en `cash_repository.py`.

En la aplicación, `add_cash_movement.py` y `close_cash_close.py` incorporan el tipo y la ganancia neta. El archivo nuevo `get_profit_report.py` arma el reporte por día.

En la infraestructura, `tables.py` y la migración `0004_cash_movement_type.py` agregan la columna. `mariadb_cash_repository.py` calcula los gastos y la ganancia por día. Los routers `cash.py` y el nuevo `reports.py` exponen los datos, y `app.py` registra el router nuevo.

La documentación se actualizó en `architecture/API-CONTRACT.md`, `aspectos-tecnicos.md` y `plan-frontend-nuevo.md`. La prueba está en `tests/unit/domain/test_cash_profit.py`.
