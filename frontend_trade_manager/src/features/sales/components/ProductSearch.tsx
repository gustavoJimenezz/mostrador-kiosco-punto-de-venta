/**
 * Buscador / lector de código de barras. Mantiene el foco para no perder caracteres del escáner.
 * Estructura: la búsqueda y el desplegable de resultados se implementan en la siguiente etapa.
 */

export function ProductSearch() {
  return (
    <section className="card sales-card sales-search">
      <h2 className="sales-card-title">Lector de código de barras / Buscador</h2>
      <div className="sales-search-field">
        <svg className="sales-search-icon" width="22" height="18" viewBox="0 0 22 18" fill="currentColor" aria-hidden="true">
          <rect x="0" y="0" width="2" height="18" />
          <rect x="4" y="0" width="1" height="18" />
          <rect x="7" y="0" width="2" height="18" />
          <rect x="11" y="0" width="1" height="18" />
          <rect x="14" y="0" width="3" height="18" />
          <rect x="19" y="0" width="1" height="18" />
          <rect x="21" y="0" width="1" height="18" />
        </svg>
        <input
          type="text"
          className="input input-lg sales-search-input"
          placeholder="Escanear código de barras o buscar por nombre de producto…"
          aria-label="Buscar producto"
          autoComplete="off"
          autoFocus
        />
        {/* Desplegable de resultados: `.sales-search-results` (siguiente etapa). */}
      </div>
    </section>
  )
}
