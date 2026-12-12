/** Helpers de presentación del historial de caja (fechas y signo de montos). */

/** Fecha local en formato `YYYY-MM-DD` (no `toISOString()`, que es UTC). */
export function toLocalDate(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${day}`
}

/** Primer día del mes en curso, en fecha local. */
export function monthStart(): string {
  const now = new Date()
  return toLocalDate(new Date(now.getFullYear(), now.getMonth(), 1))
}

/** "2026-12-03T08:00:00" → "03/12 08:00". Llega sin zona (hora local del servidor): se lee del texto. */
export function formatDateTime(value: string | null): string {
  if (!value) return '—'
  const [date, time = ''] = value.split('T')
  const [, month, day] = date.split('-')
  return `${day}/${month} ${time.slice(0, 5)}`
}

/** "2026-12-03T08:00:00" → "03/12/2026". */
export function formatDate(value: string): string {
  const [year, month, day] = value.split('T')[0].split('-')
  return `${day}/${month}/${year}`
}

/** "2026-12-03T15:20:00" → "15:20". */
export function formatTime(value: string): string {
  return (value.split('T')[1] ?? '').slice(0, 5)
}

/** `true` si el monto (texto decimal) es negativo. */
export function isNegative(amount: string): boolean {
  return amount.trim().startsWith('-')
}

/** Clase de color según el signo del monto: verde si es ≥ 0, rojo si es negativo. */
export function signClass(amount: string | null): string {
  if (amount === null) return ''
  return isNegative(amount) ? 'cash-history-negative' : 'cash-history-positive'
}
