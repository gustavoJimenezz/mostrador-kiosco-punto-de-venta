/**
 * Estado global de la caja (Zustand).
 *
 * `unknown` hasta la primera consulta; `ready` con `state` cargado; `error` si no se pudo consultar.
 * Otros features (ej. cobro ante un 409) llaman a `refresh()` para resincronizar.
 */

import { create } from 'zustand'
import { cashService } from '../services/cashService'
import type { CashCloseResponse, CashStateResponse } from '../types'

export type CashStatus = 'unknown' | 'ready' | 'error'

interface CashStore {
  status: CashStatus
  state: CashStateResponse | null
  /** Consulta `GET /api/cash/state`. */
  refresh: () => Promise<void>
  /** Abre la caja con el monto inicial (2 decimales). Propaga `ApiError` si falla. */
  open: (openingAmount: string) => Promise<void>
  /**
   * Cierra la caja con el efectivo contado (2 decimales) y devuelve el arqueo.
   * No actualiza `state`: quien llama ejecuta `refresh()` tras mostrar el resultado,
   * para que la apertura obligatoria no tape el resumen. Propaga `ApiError` si falla.
   */
  close: (closingAmount: string) => Promise<CashCloseResponse>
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

  close: (closingAmount) => cashService.close({ closing_amount: closingAmount }),

  reset: () => set({ status: 'unknown', state: null }),
}))
