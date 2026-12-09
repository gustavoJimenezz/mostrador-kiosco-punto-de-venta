/**
 * Resumen de la venta en curso: unidades, subtotal y total a pagar (valores en cero por ahora).
 */

export function SaleSummary() {
  return (
    <section className="card sales-card sales-summary">
      <h2 className="sales-summary-title">Resumen de compra</h2>
      <p className="sales-summary-items">Ítems totales: 0 unidades</p>

      <div className="sales-summary-row">
        <span>Subtotal</span>
        <span>$ 0,00</span>
      </div>

      <div className="sales-summary-total">
        <span>Total a pagar</span>
        <span className="sales-summary-total-amount">$ 0,00</span>
      </div>
    </section>
  )
}
