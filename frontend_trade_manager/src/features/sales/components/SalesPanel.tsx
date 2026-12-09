/**
 * Panel principal de venta (F1).
 * Columna izquierda: buscador, carrito e historial del día. Columna derecha: resumen y acciones.
 */

import { CartTable } from './CartTable'
import { ProductSearch } from './ProductSearch'
import { RecentSales } from './RecentSales'
import { SaleActions } from './SaleActions'
import { SaleSummary } from './SaleSummary'
import './SalesPanel.css'

export function SalesPanel() {
  return (
    <div className="sales-panel">
      <div className="sales-main">
        <ProductSearch />
        <CartTable />
        <RecentSales />
      </div>
      <aside className="sales-side">
        <SaleSummary />
        <SaleActions />
      </aside>
    </div>
  )
}
