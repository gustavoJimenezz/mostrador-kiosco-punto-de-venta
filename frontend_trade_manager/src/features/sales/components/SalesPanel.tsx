/**
 * Panel principal de venta (F1).
 * Columna izquierda: buscador, carrito e historial del día. Columna derecha: resumen y acciones.
 * F10 abre el modal "Consultar precio".
 */

import { useCallback, useEffect, useState } from 'react'
import { CartTable } from './CartTable'
import { PriceCheckModal } from './PriceCheckModal'
import { ProductSearch } from './ProductSearch'
import { RecentSales } from './RecentSales'
import { SaleActions } from './SaleActions'
import { SaleSummary } from './SaleSummary'
import './SalesPanel.css'

export function SalesPanel() {
  const [priceCheckOpen, setPriceCheckOpen] = useState(false)
  const openPriceCheck = useCallback(() => setPriceCheckOpen(true), [])
  const closePriceCheck = useCallback(() => setPriceCheckOpen(false), [])

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== 'F10') return
      // Evita que el navegador active su barra de menú.
      e.preventDefault()
      setPriceCheckOpen(true)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  return (
    <div className="sales-panel">
      <div className="sales-main">
        <ProductSearch />
        <CartTable />
        <RecentSales />
      </div>
      <aside className="sales-side">
        <SaleSummary />
        <SaleActions onPriceCheck={openPriceCheck} />
      </aside>
      {priceCheckOpen && <PriceCheckModal onClose={closePriceCheck} />}
    </div>
  )
}
