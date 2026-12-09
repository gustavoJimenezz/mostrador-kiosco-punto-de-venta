/**
 * Pantalla de inicio de sesión: el operador elige su nombre y escribe su PIN.
 * Teclado: el selector toma el foco al cargar, al elegir operador el foco pasa al PIN y Enter ingresa.
 */

import { useLoginForm } from '../hooks/useLoginForm'
import type { UserRole } from '../types'
import './LoginView.css'

const ROLE_LABEL: Record<UserRole, string> = {
  admin: 'Administrador',
  operator: 'Operador',
}

export function LoginView() {
  const form = useLoginForm()

  return (
    <div className="login-screen">
      <div className="login-box">
        <header className="login-brand">
          <div className="login-brand-title">Trade Manager POS</div>
          <div className="login-brand-subtitle">Sistema de punto de venta</div>
        </header>

        <div className="card login-card">
          <form onSubmit={form.submit} noValidate>
            <div className="form-group">
              <label className="form-label" htmlFor="login-user">Operador</label>
              <select
                id="login-user"
                className="input input-lg"
                value={form.selectedId ?? ''}
                onChange={(e) => form.selectUser(e.target.value === '' ? null : Number(e.target.value))}
                disabled={form.submitting}
                autoFocus
              >
                <option value="">
                  {form.usersLoading ? 'Cargando operadores…' : 'Seleccionar operador…'}
                </option>
                {form.users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.name} — {ROLE_LABEL[u.role] ?? u.role}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="login-pin">PIN</label>
              <input
                id="login-pin"
                ref={form.pinRef}
                type="password"
                inputMode="numeric"
                autoComplete="off"
                className="input login-pin"
                placeholder="••••"
                maxLength={8}
                value={form.pin}
                onChange={(e) => form.setPin(e.target.value)}
                disabled={form.selectedId === null}
                readOnly={form.submitting}
              />
            </div>

            {form.error && (
              <div className="msg msg-error login-error" role="alert">
                <span>{form.error}</span>
                {!form.usersLoading && form.users.length === 0 && (
                  <button type="button" className="btn btn-sm btn-danger-ghost" onClick={() => void form.reloadUsers()}>
                    Reintentar
                  </button>
                )}
              </div>
            )}

            <button type="submit" className="btn btn-primary btn-full btn-lg" disabled={!form.canSubmit}>
              {form.submitting ? 'Ingresando…' : 'Ingresar'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
