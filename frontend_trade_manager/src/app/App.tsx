/**
 * Raíz de la aplicación: recupera la sesión desde la cookie, muestra el login si no hay usuario
 * y, con sesión iniciada, el panel principal de venta (con la apertura de caja si no hay una abierta).
 */

import { useEffect } from 'react'
import { LoginView, useSession } from '../features/auth'
import { CashGate, useCashStore } from '../features/cash'
import { SalesPanel } from '../features/sales'
import { AppLayout } from './layout/AppLayout'

export default function App() {
  const { status, user, restore, logout } = useSession()
  const resetCash = useCashStore((s) => s.reset)

  useEffect(() => {
    void restore()
  }, [restore])

  if (status === 'checking') return <div className="loading">Cargando…</div>
  if (status === 'anonymous' || !user) return <LoginView />

  return (
    <AppLayout user={user} onLogout={() => void logout().then(resetCash)}>
      <SalesPanel />
      <CashGate />
    </AppLayout>
  )
}
