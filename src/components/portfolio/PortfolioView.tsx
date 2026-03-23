import { cn } from '@/utils/cn'
import { MatrixButton } from '@/components/ui/Button'
import type { Position } from '@/types/api'

interface PortfolioViewProps {
  positions: Position[]
  onSell: (position: Position) => void
}

export function PortfolioView({ positions, onSell }: PortfolioViewProps) {
  const totalValue = positions.reduce((acc, p) => acc + p.size * (p.curPrice ?? p.avgPrice), 0)
  const totalPnl = positions.reduce((acc, p) => acc + p.cashPnl, 0)

  return (
    <div className="flex flex-col gap-4 p-4">
      {/* Summary row */}
      <div className="flex gap-6 border border-matrix-border-primary p-3 bg-matrix-bg-secondary">
        <SummaryItem label="POSITIONS" value={String(positions.length)} />
        <SummaryItem label="TOTAL VALUE" value={`$${totalValue.toFixed(2)}`} />
        <SummaryItem
          label="TOTAL PNL"
          value={`${totalPnl >= 0 ? '+' : ''}$${totalPnl.toFixed(2)}`}
          valueClass={totalPnl >= 0 ? 'text-matrix-primary' : 'text-matrix-error'}
        />
      </div>

      {/* Positions table */}
      {positions.length === 0 ? (
        <div className="flex items-center justify-center p-8 border border-matrix-border-primary">
          <span className="text-matrix-muted text-xs font-mono">[NO ACTIVE POSITIONS]</span>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-xs font-mono border-collapse">
            <thead>
              <tr className="border-b border-matrix-border-primary text-matrix-muted uppercase tracking-wider">
                <th className="text-left py-2 pr-4">MARKET</th>
                <th className="text-right py-2 pr-4">SIZE</th>
                <th className="text-right py-2 pr-4">AVG PRICE</th>
                <th className="text-right py-2 pr-4">CUR PRICE</th>
                <th className="text-right py-2 pr-4">PNL $</th>
                <th className="text-right py-2 pr-4">PNL %</th>
                <th className="text-right py-2">ACTION</th>
              </tr>
            </thead>
            <tbody>
              {positions.map((pos) => {
                const pnlPositive = pos.cashPnl >= 0
                return (
                  <tr
                    key={`${pos.conditionId}-${pos.outcomeIndex}`}
                    className="border-b border-matrix-border-primary/30 hover:bg-matrix-bg-tertiary"
                  >
                    <td className="py-2 pr-4 text-matrix-primary max-w-[200px]">
                      <span className="truncate block" title={pos.title}>
                        {pos.title.length > 40 ? pos.title.slice(0, 39) + '…' : pos.title}
                      </span>
                    </td>
                    <td className="py-2 pr-4 text-right text-matrix-primary">
                      {pos.size.toFixed(2)}
                    </td>
                    <td className="py-2 pr-4 text-right text-matrix-primary">
                      ${pos.avgPrice.toFixed(3)}
                    </td>
                    <td className="py-2 pr-4 text-right text-matrix-primary">
                      {pos.curPrice != null ? `$${pos.curPrice.toFixed(3)}` : '—'}
                    </td>
                    <td className={cn('py-2 pr-4 text-right', pnlPositive ? 'text-matrix-primary' : 'text-matrix-error')}>
                      {pnlPositive ? '+' : ''}{pos.cashPnl.toFixed(2)}
                    </td>
                    <td className={cn('py-2 pr-4 text-right', pnlPositive ? 'text-matrix-primary' : 'text-matrix-error')}>
                      {pnlPositive ? '+' : ''}{pos.percentPnl.toFixed(1)}%
                    </td>
                    <td className="py-2 text-right">
                      <MatrixButton variant="danger" size="sm" onClick={() => onSell(pos)}>
                        SELL
                      </MatrixButton>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

interface SummaryItemProps {
  label: string
  value: string
  valueClass?: string
}

function SummaryItem({ label, value, valueClass = 'text-matrix-primary' }: SummaryItemProps) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-matrix-muted text-xs font-mono uppercase tracking-wider">{label}</span>
      <span className={cn('text-sm font-mono', valueClass)}>{value}</span>
    </div>
  )
}
