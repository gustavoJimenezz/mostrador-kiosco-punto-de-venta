/**
 * Tabla de productos agregados a la venta en curso (estructura, sin ítems todavía).
 */

export function CartTable() {
  return (
    <section className="card sales-card sales-cart">
      <h2 className="sales-card-title">Productos agregados</h2>
      <div className="sales-table-scroll">
        <table className="table">
          <thead>
            <tr>
              <th>Código</th>
              <th>Producto</th>
              <th className="text-center">Cantidad</th>
              <th className="text-right">P. unitario</th>
              <th className="text-right">Total</th>
              <th aria-label="Acciones" />
            </tr>
          </thead>
          <tbody>
            <tr>
              <td colSpan={6} className="table-empty">
                Sin productos. Escaneá un código o buscá por nombre.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="sales-card-footer">0 productos agregados • 0 unidades totales</p>
    </section>
  )
}
