/** Llamadas HTTP de `/api/cash`. */

import { httpClient } from '../../../shared/lib/httpClient'
import type { CashStateResponse, OpenCashRequest } from '../types'

export const cashService = {
  /** Estado de la caja abierta (o `is_open: false`). */
  getState: () => httpClient.get<CashStateResponse>('/cash/state'),

  /** Abre la caja a nombre del usuario de la sesión; si ya hay una abierta, la devuelve. */
  open: (body: OpenCashRequest) => httpClient.post<CashStateResponse>('/cash/open', body),
}
