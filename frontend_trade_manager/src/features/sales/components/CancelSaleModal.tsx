/**
 * Confirmación de anulación de una venta (`DELETE /api/sales/{id}`).
 * Repone el stock y la venta deja de contar en el cierre de la caja abierta. Enter confirma, Esc cancela.
 */

import { useState } from 'react'
import { Modal } from '../../../shared/components/Modal'
import { formatTime } from '../../../shared/lib/dates'
import { formatMoney } from '../../../shared/lib/format'
import { salesErrorMessage } from '../hooks/useSalesHistory'
import type { SaleHistoryItem } from '../types'

interface CancelSaleModalProps {
  sale: SaleHistoryItem
  onConfirm: (saleId: string) => Promise<void>
  onClose: () => void
}

export function CancelSaleModal({ sale, onConfirm, onClose }: CancelSaleModalProps) {
  const [error, setError] = useState('')
  const [cancelling, setCancelling] = useState(false)

  const confirm = async () => {
    if (cancelling) return
    setError('')
    setCancelling(true)
    try {
      await onConfirm(sale.id)
    } catch (err) {
      setError(salesErrorMessage(err, 'No se pudo anular la venta.'))
      setCancelling(false)
    }
  }

  return (
    <Modal title="Anular venta" size="sm" onClose={onClose}>
      <p>
        ¿Anular la venta de las <strong>{formatTime(sale.timestamp)}</strong> por{' '}
        <strong>{formatMoney(sale.total_amount)}</strong>? Se repone el stock de sus productos y deja de contar en
        el cierre de caja.
      </p>
      {error && (
        <div className="msg msg-error" role="alert">
          {error}
        </div>
      )}
      <div className="sales-history-modal-actions">
        <button type="button" className="btn btn-secondary" onClick={onClose}>
          Cancelar
        </button>
        <button type="button" className="btn btn-danger" autoFocus disabled={cancelling} onClick={() => void confirm()}>
          {cancelling ? 'Anulando…' : 'Anular venta'}
        </button>
      </div>
    </Modal>
  )
}
