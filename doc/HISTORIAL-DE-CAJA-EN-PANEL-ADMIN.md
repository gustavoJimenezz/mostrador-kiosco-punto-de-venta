# Historial de caja en el panel de administrador

El panel de administrador tiene ahora un menú lateral, y su primera sección es el Historial de caja, ya conectado a la API. Desde ahí el administrador puede revisar las cajas de un rango de fechas y abrir el detalle de cualquiera de ellas.

## Cambios realizados
Al entrar a la sección se cargan las cajas abiertas desde el primer día del mes hasta hoy. Se puede elegir otro rango y pulsar "Consultar". Arriba de la tabla, un resumen muestra la cantidad de cajas, el total vendido y la ganancia neta total; esta última suma solo las cajas cerradas, porque las abiertas todavía no tienen ganancia calculada. Si el servidor rechaza la consulta, por ejemplo por un rango de fechas inválido, se muestra su mensaje de error.

Con un clic o con Enter sobre una fila se abre el detalle de esa caja. El detalle muestra los horarios de apertura y cierre, las ventas por medio de pago tal como las devuelve el servidor, la rentabilidad (costo, ganancia bruta, gastos, ganancia neta y margen) y la conciliación de efectivo con el sobrante o faltante. Al final se listan los movimientos manuales de la caja: ingresos, gastos, retiros y pagos a proveedor. En una caja que sigue abierta, la rentabilidad aparece como "Disponible al cerrar la caja". Con Esc o con el botón "Volver al listado" se regresa a la tabla, y se conservan las fechas y los resultados.

Los montos calculados, como el efectivo esperado, la diferencia y las ganancias, se toman del servidor sin recalcularlos en el navegador. Los totales del resumen se suman en centavos para no perder precisión.

## Archivos afectados
`features/admin/components/AdminPanel.tsx` arma el menú lateral y muestra la sección activa. `features/cash/components/CashHistoryView.tsx` es el listado con el resumen, y `CashCloseDetail.tsx` es la vista de detalle de una caja. Las consultas a `GET /api/cash/history` y `GET /api/cash/movements/{id}` están en `features/cash/services/cashService.ts`, y el estado de carga y de error, en `features/cash/hooks/useCashHistory.ts`. Los formatos de fecha y de color por signo están en `features/cash/lib/format.ts`. La suma de montos con signo se agregó en `shared/lib/decimal.ts`. El avance quedó registrado en `doc/plan-frontend-nuevo.md`.
