/**
 * Panel principal de venta (F1).
 * Columna izquierda: buscador, carrito e historial del día. Columna derecha: resumen y acciones.
 * F10 abre "Consultar precio"; F12 / F4 abren el cobro si hay productos en el carrito.
 * El botón "Cerrar caja" abre su confirmación (sin atajo).
 * Los atajos se ignoran mientras haya un modal abierto (propio o externo, vía `shortcutsEnabled`)
 * o la caja esté cerrada.
 */

import { useCallback, useEffect, useState } from 'react'
import { formatMoney } from '../../../shared/lib/format'
import { CloseCashModal, useCashStore } from '../../cash'
import { useCartStore } from '../hooks/useCartStore'
import type { CheckoutResult } from '../hooks/useCheckout'
import { CartTable } from './CartTable'
import { CheckoutModal } from './CheckoutModal'
import { PriceCheckModal } from './PriceCheckModal'
import { ProductSearch } from './ProductSearch'
import { RecentSales } from './RecentSales'
import { SaleActions } from './SaleActions'
import { SaleSummary } from './SaleSummary'
import { focusSearchInput } from '../lib/searchFocus'
import './SalesPanel.css'

type PanelModal = 'none' | 'priceCheck' | 'checkout' | 'closeCash'

const TOAST_MS = 5000

interface SalesPanelProps {
  /** `false` mientras otro modal de la app (ej. acceso de administrador) está abierto. Por defecto `true`. */
  shortcutsEnabled?: boolean
}

export function SalesPanel({ shortcutsEnabled = true }: SalesPanelProps) {
  const [modal, setModal] = useState<PanelModal>('none')
  const [toast, setToast] = useState('')
  const hasItems = useCartStore((s) => s.items.length > 0)
  const cashOpen = useCashStore((s) => s.state?.is_open ?? false)

  const closeModal = useCallback(() => setModal('none'), [])
  const openPriceCheck = useCallback(() => setModal('priceCheck'), [])
  const openCloseCash = useCallback(() => setModal('closeCash'), [])
  const openCheckout = useCallback(() => {
    if (hasItems) setModal('checkout')
  }, [hasItems])

  const handleSaleDone = useCallback((result: CheckoutResult) => {
    setModal('none')
    setToast(`Venta registrada · Vuelto: ${formatMoney(result.change)}`)
    focusSearchInput()
  }, [])

  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(''), TOAST_MS)
    return () => window.clearTimeout(timer)
  }, [toast])

  useEffect(() => {
    if (!shortcutsEnabled || modal !== 'none' || !cashOpen) return
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'F10') {
        // Evita que el navegador active su barra de menú.
        e.preventDefault()
        setModal('priceCheck')
      } else if (e.key === 'F12' || e.key === 'F4') {
        // Evita las herramientas de desarrollo (F12) y la barra de direcciones (F4).
        e.preventDefault()
        if (hasItems) setModal('checkout')
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [shortcutsEnabled, modal, cashOpen, hasItems])

  return (
    <div className="sales-panel">
      <div className="sales-main">
        <ProductSearch />
        <CartTable />
        <RecentSales />
      </div>
      <aside className="sales-side">
        <SaleSummary />
        {toast && <p className="msg msg-success sales-toast" role="status">{toast}</p>}
        <SaleActions onPriceCheck={openPriceCheck} onCheckout={openCheckout} onCloseCash={openCloseCash} />
      </aside>
      {modal === 'priceCheck' && <PriceCheckModal onClose={closeModal} />}
      {modal === 'checkout' && <CheckoutModal onClose={closeModal} onSuccess={handleSaleDone} />}
      {modal === 'closeCash' && <CloseCashModal onClose={closeModal} hasPendingItems={hasItems} />}
    </div>
  )
}
