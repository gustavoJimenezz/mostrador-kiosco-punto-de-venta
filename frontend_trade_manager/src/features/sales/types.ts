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
