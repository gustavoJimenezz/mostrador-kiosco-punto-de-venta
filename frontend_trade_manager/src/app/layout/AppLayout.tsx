/**
 * Layout de la sesión iniciada: header fijo y área de contenido con scroll propio.
 */

import type { ReactNode } from 'react'
import type { SessionUser } from '../../features/auth'
import { AppHeader } from './AppHeader'
import './AppLayout.css'

interface AppLayoutProps {
  user: SessionUser
  onLogout: () => void
  children: ReactNode
}

export function AppLayout({ user, onLogout, children }: AppLayoutProps) {
  return (
    <>
      <AppHeader user={user} onLogout={onLogout} />
      <main className="app-content">{children}</main>
    </>
  )
}
