/**
 * Modal base: overlay, título y cuerpo con scroll propio.
 * Esc o clic fuera del contenido cierran (`onClose`).
 */

import { useEffect, useId, type ReactNode } from 'react'
import './Modal.css'

export type ModalSize = 'sm' | 'md' | 'lg'

interface ModalProps {
  title: string
  onClose: () => void
  size?: ModalSize
  children: ReactNode
}

export function Modal({ title, onClose, size = 'md', children }: ModalProps) {
  const titleId = useId()

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        onClose()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [onClose])

  return (
    <div className="modal-overlay" onMouseDown={onClose}>
      <div
        className={`modal modal-${size}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        onMouseDown={(e) => e.stopPropagation()}
      >
        <header className="modal-header">
          <h2 id={titleId} className="modal-title">{title}</h2>
          <button type="button" className="modal-close" aria-label="Cerrar" onClick={onClose}>
            ×
          </button>
        </header>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  )
}
