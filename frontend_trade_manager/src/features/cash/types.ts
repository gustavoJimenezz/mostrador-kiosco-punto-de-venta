/**
 * Tipos del feature de caja, derivados de `doc/architecture/API-CONTRACT.md` §5.
 * Montos como `string` (2 decimales).
 */

/** Total cobrado con un medio de pago en la caja abierta. */
export interface PaymentMethodTotal {
  code: string
  name: string
  total: string
}

/** Estado de la caja (`CashStateResponse`). Sin caja abierta: `is_open: false` e `id: null`. */
export interface CashStateResponse {
  id: number | null
  is_open: boolean
  user_id: number | null
  opened_at: string | null
  opening_amount: string
  totals_by_payment_method: PaymentMethodTotal[]
  movements_total: string
  total_sales: string
  expected_cash: string
}

/** Body de `POST /api/cash/open`. */
export interface OpenCashRequest {
  opening_amount: string
}

/** Body de `POST /api/cash/close`. */
export interface CloseCashRequest {
  closing_amount: string
}

/** Respuesta de `POST /api/cash/close`: arqueo y rentabilidad calculados en el servidor. */
export interface CashCloseResponse {
  id: number
  closed_at: string
  closing_amount: string
  totals_by_payment_method: PaymentMethodTotal[]
  total_sales: string
  expected_cash: string
  /** `closing_amount − expected_cash`: positivo = sobrante, negativo = faltante. */
  cash_difference: string
  total_cost_estimate: string
  gross_profit: string
  expenses_total: string
  net_profit: string
  margin_percent: string
  total_sales_count: number
}
