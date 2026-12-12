/**
 * Panel de administrador: menú lateral con las secciones y área de contenido con la sección activa.
 * Las secciones se agregan una por vez según `doc/plan-frontend-nuevo.md`.
 */

import { useState } from 'react'
import { CashHistoryView } from '../../cash'
import './AdminPanel.css'

/** Secciones disponibles del panel de administrador. */
type AdminSection = 'cash_history'

interface NavItem {
  key: AdminSection
  label: string
}

const NAV_ITEMS: NavItem[] = [{ key: 'cash_history', label: 'Historial de caja' }]

export function AdminPanel() {
  const [section, setSection] = useState<AdminSection>('cash_history')

  return (
    <div className="admin-panel">
      <nav className="admin-sidebar" aria-label="Secciones de administración">
        {NAV_ITEMS.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`admin-sidebar-item${section === item.key ? ' active' : ''}`}
            aria-current={section === item.key ? 'page' : undefined}
            onClick={() => setSection(item.key)}
          >
            {item.label}
          </button>
        ))}
      </nav>

      <section className="admin-content">{section === 'cash_history' && <CashHistoryView />}</section>
    </div>
  )
}
