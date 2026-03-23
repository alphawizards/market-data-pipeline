import { cn } from '@/utils/cn'
import { MatrixButton } from '@/components/ui/Button'
import type { StrategyStats } from '@/types/api'

interface StrategyControlProps {
  strategies: StrategyStats[]
  onToggle: (strategyName: string) => void
}

export function StrategyControl({ strategies, onToggle }: StrategyControlProps) {
  return (
    <div className="flex flex-col gap-3">
      {strategies.map((strategy) => (
        <div
          key={strategy.name}
          className="border border-matrix-border-primary p-3 bg-matrix-bg-secondary"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-matrix-primary text-xs font-mono uppercase tracking-wider">
              {strategy.name}
            </span>
            <div className="flex items-center gap-3">
              <span
                className={cn(
                  'text-xs font-mono uppercase',
                  strategy.enabled ? 'text-matrix-primary' : 'text-matrix-muted',
                )}
              >
                {strategy.enabled ? 'ACTIVE' : 'INACTIVE'}
              </span>
              <MatrixButton
                variant={strategy.enabled ? 'danger' : 'primary'}
                size="sm"
                onClick={() => onToggle(strategy.name)}
              >
                {strategy.enabled ? 'STOP' : 'START'}
              </MatrixButton>
            </div>
          </div>

          <div className="flex gap-4 text-xs font-mono">
            <span className="text-matrix-muted">
              TRADES: <span className="text-matrix-primary">{strategy.tradesExecuted}</span>
            </span>
            <span className="text-matrix-muted">
              PNL:{' '}
              <span
                className={cn(
                  strategy.pnl >= 0 ? 'text-matrix-primary' : 'text-matrix-error',
                )}
              >
                {strategy.pnl >= 0 ? '+' : ''}
                {strategy.pnl.toFixed(2)}
              </span>
            </span>
            {strategy.winRate !== null && (
              <span className="text-matrix-muted">
                WIN: <span className="text-matrix-primary">{(strategy.winRate * 100).toFixed(0)}%</span>
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
