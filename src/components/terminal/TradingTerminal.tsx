import { MarketList } from './parts/MarketList'
import { StrategyControl } from './parts/StrategyControl'
import { PortfolioPanel } from './parts/PortfolioPanel'
import { MainChart } from './MainChart'
import type { Market, Position, StrategyStats } from '@/types/api'

interface TradingTerminalProps {
  markets: Market[]
  selectedMarketId: string | null
  onSelectMarket: (market: Market) => void
  priceData: number[]
  positions: Position[]
  onSell: (position: Position) => void
  strategies: StrategyStats[]
  onToggleStrategy: (name: string) => void
}

export function TradingTerminal({
  markets,
  selectedMarketId,
  onSelectMarket,
  priceData,
  positions,
  onSell,
  strategies,
  onToggleStrategy,
}: TradingTerminalProps) {
  function handleSelectById(id: string) {
    const market = markets.find((m) => m.id === id)
    if (market) onSelectMarket(market)
  }

  return (
    <div className="grid grid-cols-[200px_1fr_200px] h-full overflow-hidden">
      {/* Left: market list */}
      <div className="border-r border-matrix-border-primary overflow-hidden flex flex-col">
        <div className="text-matrix-muted text-xs font-mono uppercase tracking-wider px-3 py-2 border-b border-matrix-border-primary">
          MARKETS
        </div>
        <div className="flex-1 overflow-hidden">
          <MarketList
            markets={markets}
            selectedMarketId={selectedMarketId ?? undefined}
            onSelectMarket={onSelectMarket}
          />
        </div>
      </div>

      {/* Center: chart + strategy */}
      <div className="flex flex-col overflow-hidden border-r border-matrix-border-primary">
        {/* Top 70%: chart */}
        <div className="flex-[7] overflow-hidden p-2">
          <MainChart
            markets={markets}
            selectedMarketId={selectedMarketId}
            onSelectMarket={handleSelectById}
            priceData={priceData}
          />
        </div>

        {/* Bottom 30%: strategy control */}
        <div className="flex-[3] overflow-y-auto border-t border-matrix-border-primary p-2">
          <div className="text-matrix-muted text-xs font-mono uppercase tracking-wider mb-2">
            STRATEGIES
          </div>
          <StrategyControl strategies={strategies} onToggle={onToggleStrategy} />
        </div>
      </div>

      {/* Right: portfolio */}
      <div className="overflow-hidden flex flex-col">
        <div className="text-matrix-muted text-xs font-mono uppercase tracking-wider px-3 py-2 border-b border-matrix-border-primary">
          PORTFOLIO
        </div>
        <div className="flex-1 overflow-hidden">
          <PortfolioPanel positions={positions} onSell={onSell} />
        </div>
      </div>
    </div>
  )
}
