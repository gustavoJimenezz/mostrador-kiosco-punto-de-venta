/**
 * Acciones de la venta: consultar precio (F6) y cobrar (F12). Sin comportamiento todavía;
 * "Cobrar" se habilita solo cuando hay productos en el carrito.
 */

import { useCartStore } from '../hooks/useCartStore'

export function SaleActions() {
  const hasItems = useCartStore((state) => state.items.length > 0)

  return (
    <section className="card sales-card sales-actions">
      <button type="button" className="btn btn-secondary btn-full btn-lg sales-action-btn" disabled>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M20.59 13.41 13.42 20.58a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z" />
          <circle cx="7" cy="7" r="1.5" />
        </svg>
        [F6] Consultar precio
      </button>
      <button type="button" className="btn btn-success btn-full sales-checkout-btn" disabled={!hasItems}>
        [F12] Cobrar
      </button>
      <p className="sales-actions-hint">(Abre el modal para finalizar o cancelar la compra)</p>
    </section>
  )
}
