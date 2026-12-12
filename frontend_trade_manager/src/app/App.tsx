/**
 * Raíz de la aplicación: recupera la sesión desde la cookie, muestra el login si no hay usuario
 * y, con sesión iniciada, el panel de venta (con la apertura de caja si no hay una abierta)
 * o el panel de administrador, al que se entra validando un usuario admin desde el menú del header.
 */

import { useEffect, useState } from 'react'
import { AdminPanel } from '../features/admin'
import { AdminAccessModal, LoginView, useSession } from '../features/auth'
import { CashGate, useCashStore } from '../features/cash'
import { SalesPanel } from '../features/sales'
import { AppLayout, type AppView } from './layout/AppLayout'

export default function App() {
  const { status, user, restore, logout } = useSession()
  const resetCash = useCashStore((s) => s.reset)
  const [view, setView] = useState<AppView>('sales')
  const [adminAccessOpen, setAdminAccessOpen] = useState(false)

  useEffect(() => {
    void restore()
  }, [restore])

  if (status === 'checking') return <div className="loading">Cargando…</div>
  if (status === 'anonymous' || !user) return <LoginView />

  const handleLogout = () => {
    setView('sales')
    setAdminAccessOpen(false)
    void logout().then(resetCash)
  }

  return (
    <AppLayout
      user={user}
      view={view}
      onOpenAdmin={() => setAdminAccessOpen(true)}
      onOpenSales={() => setView('sales')}
      onLogout={handleLogout}
    >
      {view === 'admin' ? (
        <AdminPanel />
      ) : (
        <>
          <SalesPanel shortcutsEnabled={!adminAccessOpen} />
          <CashGate />
        </>
      )}
      {adminAccessOpen && (
        <AdminAccessModal
          onClose={() => setAdminAccessOpen(false)}
          onSuccess={() => {
            setAdminAccessOpen(false)
            setView('admin')
          }}
        />
      )}
    </AppLayout>
  )
}
