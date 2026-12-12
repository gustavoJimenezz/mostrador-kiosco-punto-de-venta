/** Llamadas HTTP de `/api/sales`. */

import { httpClient } from '../../../shared/lib/httpClient'
import type { SaleCreateRequest, SaleCreatedResponse } from '../types'

export const salesService = {
  /** Registra la venta en una sola transacción. 409 sin caja abierta; 422 por stock, pagos o cantidades. */
  create: (body: SaleCreateRequest) => httpClient.post<SaleCreatedResponse>('/sales', body),
}
