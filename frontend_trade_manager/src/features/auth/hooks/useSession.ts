/**
 * Estado global de la sesión (Zustand).
 *
 * `checking` mientras se consulta `/auth/me` al arrancar; luego `authenticated` o `anonymous`.
 */

import { create } from 'zustand'
import { authService } from '../services/authService'
import type { SessionUser } from '../types'

export type SessionStatus = 'checking' | 'authenticated' | 'anonymous'

interface SessionState {
  status: SessionStatus
  user: SessionUser | null
  /** Recupera la sesión existente desde la cookie (al cargar la app). */
  restore: () => Promise<void>
  /** Registra el usuario devuelto por un login exitoso. */
  setUser: (user: SessionUser) => void
  /** Cierra la sesión en el servidor y limpia el estado local. */
  logout: () => Promise<void>
}

export const useSession = create<SessionState>((set) => ({
  status: 'checking',
  user: null,

  restore: async () => {
    try {
      const user = await authService.me()
      set({ status: 'authenticated', user })
    } catch {
      set({ status: 'anonymous', user: null })
    }
  },

  setUser: (user) => set({ status: 'authenticated', user }),

  logout: async () => {
    try {
      await authService.logout()
    } finally {
      set({ status: 'anonymous', user: null })
    }
  },
}))
