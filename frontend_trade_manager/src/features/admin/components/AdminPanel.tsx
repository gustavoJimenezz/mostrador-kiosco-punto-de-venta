/**
 * Panel de administrador. Por ahora vacío: las secciones (inventario, historial de caja y de ventas,
 * stock, importación, etc.) se agregan una por vez según `doc/plan-frontend-nuevo.md`.
 */

import './AdminPanel.css'

export function AdminPanel() {
  return (
    <section className="admin-panel">
      <header className="admin-panel-header">
        <h1 className="admin-panel-title">Panel de administrador</h1>
      </header>
      <div className="admin-panel-empty">Todavía no hay secciones disponibles.</div>
    </section>
  )
}
