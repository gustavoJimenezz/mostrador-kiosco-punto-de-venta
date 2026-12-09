/** Contratos de `/api/auth` (`doc/architecture/API-CONTRACT.md` §2). */

/** Valores de `UserRole` del backend (`domain/models/user.py`). */
export type UserRole = 'admin' | 'operator'

/** Ítem de `GET /api/auth/users`. */
export interface UserListItem {
  id: number
  name: string
  role: UserRole
}

/** Body de `POST /api/auth/login`. */
export interface LoginRequest {
  user_id: number
  pin: string
}

/** Respuesta de `POST /api/auth/login` y `GET /api/auth/me`. */
export interface SessionUser {
  user_id: number
  user_name: string
  user_role: UserRole
}
