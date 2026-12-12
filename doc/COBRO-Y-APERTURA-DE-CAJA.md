# Cobro de ventas (F12 / F4) y apertura de caja

Ahora el cajero puede cerrar una venta desde el panel principal. Antes el botón "Cobrar" no hacía nada. Para vender hace falta una caja abierta, así que también se agregó la apertura de caja al iniciar sesión.

## Cambios realizados

Con F12, F4 o el botón "Cobrar" se abre el modal "Confirmar venta", siempre que haya productos en el carrito. El modal muestra el total a cobrar y los medios de pago configurados en el sistema, con Efectivo elegido por defecto. Las flechas arriba y abajo cambian el medio de pago.

Si se paga en efectivo, el monto entregado ya viene cargado con el total para ahorrar tiempo. El cajero solo lo cambia si el cliente paga con un billete mayor, y el vuelto se calcula mientras escribe. Si el monto es menor al total, aparece "Monto insuficiente" y la venta no se puede confirmar. Con otros medios de pago se cobra el total exacto, sin pedir monto.

Enter confirma la venta y Esc la cancela sin tocar el carrito. Si la venta se registra, el carrito se vacía, el foco vuelve al buscador y durante unos segundos aparece un aviso con el vuelto a entregar. Si el servidor la rechaza, por ejemplo por falta de stock, el motivo se muestra en el mismo modal. El vuelto se usa solo en pantalla: al servidor se envía el total exacto, que es lo que queda registrado.

Al iniciar sesión el sistema revisa si hay una caja abierta. Si no la hay, muestra un modal obligatorio para ingresar el efectivo inicial, y no se puede vender hasta abrirla. El header indica si la caja está abierta y desde qué hora. Si durante el turno alguien cierra la caja, el próximo cobro vuelve a pedir la apertura.

Por ahora cada venta se cobra con un solo medio de pago. Los pagos mixtos quedan pendientes.

## Archivos afectados

El cobro vive en `features/sales/`:
- `CheckoutModal.tsx` es el modal.
- `useCheckout.ts` calcula el vuelto y registra la venta.
- `usePaymentMethods.ts` carga los medios de pago.
- `salesService.ts` y `paymentMethodsService.ts` hacen las llamadas al servidor.
- `SalesPanel.tsx` maneja los atajos de teclado y el aviso de venta registrada.
- `SaleActions.tsx` activa el botón "Cobrar".
- `SalesPanel.css` y `types.ts` suman los estilos y los tipos nuevos.

La apertura de caja es un feature nuevo, `features/cash/`, con el modal de apertura y el estado de la caja. `App.tsx` lo muestra después del login y `AppHeader.tsx` lee de ahí el estado de la caja. El modal base `shared/components/Modal.tsx` ahora admite modales que no se pueden cerrar con Esc ni con un clic afuera.

La documentación se actualizó en `doc/plan-frontend-nuevo.md`.
