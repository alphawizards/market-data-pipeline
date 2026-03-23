import { cn } from '@/utils/cn'
import { MatrixButton } from '@/components/ui/Button'
import type { Position } from '@/types/api'

interface PortfolioPanelProps {
  positions: Position[]
  onSell: (position: Position) => void
}

function truncate(str: string, max: number): string {
  return str.length > max ? str.slice(0, max - 1) + '…' : str
}

export function PortfolioPanel({ positions, onSell }: PortfolioPanelProps) {
  if (positions.length === 0) {
    return (
      <div className="flex items-center justify-center h-full p-4">
        <span className="text-matrix-muted text-xs font-mono">[NO ACTIVE POSITIONS]</span>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-2 max-h-full overflow-y-auto">
      {positions.map((pos) => {
        const pnlPositive = pos.cashPnl >= 0
        return (
          <div
            key={`${pos.conditionId}-${pos.outcomeIndex}`}
            className="border border-matrix-border-primary p-2 bg-matrix-bg-secondary"
          >
            <p className="text-matrix-primary text-xs font-mono leading-snug mb-1">
              {truncate(pos.title, 30)}
            </p>
            <div className="flex flex-col gap-0.5 text-xs font-mono">
              <span className="text-matrix-muted">
                SIZE: <span className="text-matrix-primary">{pos.size.toFixed(2)}</span>
              </span>
              <span className="text-matrix-muted">
                AVG: <span className="text-matrix-primary">${pos.avgPrice.toFixed(3)}</span>
              </span>
              {pos.curPrice != null && (
                <span className="text-matrix-muted">
                  CUR: <span className="text-matrix-primary">${pos.curPrice.toFixed(3)}</span>
                </span>
              )}
              <span className="text-matrix-muted">
                PNL:{' '}
                <span className={cn(pnlPositive ? 'text-matrix-primary' : 'text-matrix-error')}>
                  {pnlPositive ? '+' : ''}
                  {pos.cashPnl.toFixed(2)}
                </span>
              </span>
            </div>
            <div className="mt-2">
              <MatrixButton variant="danger" size="sm" onClick={() => onSell(pos)}>
                SELL
              </MatrixButton>
            </div>
          </div>
        )
      })}
    </div>
  )
}
