/** Llamadas HTTP de `/api/auth`. */

import { httpClient } from '../../../shared/lib/httpClient'
import type { LoginRequest, SessionUser, UserListItem } from '../types'

export const authService = {
  /** Usuarios activos para elegir en el login (público). */
  listUsers: () => httpClient.get<UserListItem[]>('/auth/users'),

  /** Inicia sesión con PIN; el servidor setea la cookie. 401 si el PIN es incorrecto. */
  login: (body: LoginRequest) => httpClient.post<SessionUser>('/auth/login', body),

  /** Cierra la sesión activa. */
  logout: () => httpClient.post<{ detail: string }>('/auth/logout'),

  /** Sesión activa. 401 si no hay sesión. */
  me: () => httpClient.get<SessionUser>('/auth/me'),
}
