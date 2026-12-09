/**
 * Raíz de la aplicación: recupera la sesión desde la cookie, muestra el login si no hay usuario
 * y, con sesión iniciada, el panel principal de venta.
 */

import { useEffect } from 'react'
import { LoginView, useSession } from '../features/auth'
import { SalesPanel } from '../features/sales'
import { AppLayout } from './layout/AppLayout'

export default function App() {
  const { status, user, restore, logout } = useSession()

  useEffect(() => {
    void restore()
  }, [restore])

  if (status === 'checking') return <div className="loading">Cargando…</div>
  if (status === 'anonymous' || !user) return <LoginView />

  return (
    <AppLayout user={user} onLogout={() => void logout()}>
      <SalesPanel />
    </AppLayout>
  )
}
