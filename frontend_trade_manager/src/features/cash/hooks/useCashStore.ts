/**
 * Estado global de la caja (Zustand).
 *
 * `unknown` hasta la primera consulta; `ready` con `state` cargado; `error` si no se pudo consultar.
 * Otros features (ej. cobro ante un 409) llaman a `refresh()` para resincronizar.
 */

import { create } from 'zustand'
import { cashService } from '../services/cashService'
import type { CashStateResponse } from '../types'

export type CashStatus = 'unknown' | 'ready' | 'error'

interface CashStore {
  status: CashStatus
  state: CashStateResponse | null
  /** Consulta `GET /api/cash/state`. */
  refresh: () => Promise<void>
  /** Abre la caja con el monto inicial (2 decimales). Propaga `ApiError` si falla. */
  open: (openingAmount: string) => Promise<void>
  /** Limpia el estado (al cerrar sesión). */
  reset: () => void
}

export const useCashStore = create<CashStore>((set) => ({
  status: 'unknown',
  state: null,

  refresh: async () => {
    try {
      const state = await cashService.getState()
      set({ status: 'ready', state })
    } catch {
      set({ status: 'error' })
    }
  },

  open: async (openingAmount) => {
    const state = await cashService.open({ opening_amount: openingAmount })
    set({ status: 'ready', state })
  },

  reset: () => set({ status: 'unknown', state: null }),
}))
