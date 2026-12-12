/**
 * Tipos del feature de ventas, derivados de `doc/architecture/API-CONTRACT.md`.
 * Montos y cantidades viajan como `string` (nunca `number`).
 */

/** Variante tal como la usa el POS (`VariantResponse`). */
export interface VariantResponse {
  variant_id: number
  product_id: number
  product_name: string
  /** Nombre del producto, más " — label" si la variante no es "Estándar". */
  display_name: string
  label: string
  barcode: string | null
  /** `UN`, `KG`, `LT`, … */
  unit: string
  /** Precio de venta por unidad de medida (2 decimales). */
  current_price: string
  /** Stock con 3 decimales. */
  stock: string
  is_low_stock: boolean
  category_id: number | null
  category_name: string | null
}

/** Línea del carrito (solo cliente). El precio lo fija el servidor al vender. */
export interface CartItem {
  variant_id: number
  barcode: string | null
  display_name: string
  unit: string
  /** Precio unitario mostrado (2 decimales), tomado de `current_price`. */
  unit_price: string
  /** Cantidad con 3 decimales, ej. `"1.000"` o `"0.350"`. */
  quantity: string
}

/** Medio de pago configurable (`GET /api/payment-methods`). Solo `CASH` lleva vuelto. */
export interface PaymentMethod {
  id: number
  /** Código estable, ej. `CASH`, `DEBIT`. */
  code: string
  name: string
  is_active: boolean
}

/** Body de `POST /api/sales`. La suma de `payments[].amount` debe ser igual al total exacto. */
export interface SaleCreateRequest {
  items: { variant_id: number; quantity: string }[]
  payments: { payment_method_id: number; amount: string }[]
}

/** Respuesta 201 de `POST /api/sales`. */
export interface SaleCreatedResponse {
  id: string
  timestamp: string
  total_amount: string
  items: { variant_id: number; quantity: string; price_at_sale: string; subtotal: string }[]
  payments: { payment_method_id: number; amount: string }[]
}

/** Pago de una venta del historial (`GET /api/sales`). */
export interface SaleHistoryPayment {
  payment_method_id: number
  /** `null` si el medio ya no existe. */
  payment_method_name: string | null
  amount: string
}

/** Producto vendido, con el precio fijado al vender. */
export interface SaleHistoryLine {
  variant_id: number
  product_name: string
  label: string
  unit: string
  /** Cantidad con 3 decimales. */
  quantity: string
  price_at_sale: string
  subtotal: string
}

/** Venta del historial del día, incluidas las anuladas (`GET /api/sales?date=`). */
export interface SaleHistoryItem {
  id: string
  /** Caja en la que se registró: solo se anulan las de la caja abierta. */
  cash_close_id: number
  timestamp: string
  total_amount: string
  is_cancelled: boolean
  cancelled_at: string | null
  payments: SaleHistoryPayment[]
  items: SaleHistoryLine[]
}
