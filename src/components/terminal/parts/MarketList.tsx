import { cn } from '@/utils/cn'
import type { Market } from '@/types/api'

interface MarketListProps {
  markets: Market[]
  selectedMarketId?: string
  onSelectMarket: (market: Market) => void
}

function truncate(str: string, max: number): string {
  return str.length > max ? str.slice(0, max - 1) + '…' : str
}

export function MarketList({ markets, selectedMarketId, onSelectMarket }: MarketListProps) {
  if (markets.length === 0) {
    return (
      <div className="flex items-center justify-center h-full p-4">
        <span className="text-matrix-muted text-xs font-mono">[NO MARKETS FOUND]</span>
      </div>
    )
  }

  return (
    <div className="max-h-full overflow-y-auto">
      {markets.map((market) => {
        const isSelected = market.id === selectedMarketId
        const yesOdds = market.outcomePrices[0] != null
          ? (market.outcomePrices[0] * 100).toFixed(0)
          : '--'
        const noOdds = market.outcomePrices[1] != null
          ? (market.outcomePrices[1] * 100).toFixed(0)
          : '--'

        return (
          <button
            key={market.id}
            onClick={() => onSelectMarket(market)}
            className={cn(
              'w-full text-left px-3 py-2 border-l-2 transition-colors duration-100',
              isSelected
                ? 'border-matrix-primary bg-matrix-bg-tertiary'
                : 'border-transparent hover:bg-matrix-bg-tertiary',
            )}
          >
            <p className="text-matrix-primary text-xs font-mono leading-snug">
              {truncate(market.question, 40)}
            </p>
            <p className="text-matrix-muted text-xs font-mono mt-0.5">
              YES: {yesOdds}% / NO: {noOdds}% &nbsp;·&nbsp; ${market.liquidity.toLocaleString()}
            </p>
          </button>
        )
      })}
    </div>
  )
}
