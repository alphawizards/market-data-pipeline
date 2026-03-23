import { useState } from 'react'
import { MarketList } from '@/components/terminal/parts/MarketList'
import { MatrixCard } from '@/components/ui/Card'
import type { Market } from '@/types/api'

interface MarketsViewProps {
  markets: Market[]
}

export function MarketsView({ markets }: MarketsViewProps) {
  const [selectedMarket, setSelectedMarket] = useState<Market | null>(null)

  return (
    <div className="flex flex-col gap-4 p-4 h-full overflow-hidden">
      {/* Market list — full width */}
      <div className="flex-1 min-h-0 border border-matrix-border-primary overflow-hidden">
        <MarketList
          markets={markets}
          selectedMarketId={selectedMarket?.id}
          onSelectMarket={setSelectedMarket}
        />
      </div>

      {/* Detail panel */}
      <div className="shrink-0">
        {selectedMarket ? (
          <MatrixCard title="MARKET DETAILS" glow>
            <div className="grid grid-cols-2 gap-x-6 gap-y-2">
              <Detail label="QUESTION"  value={selectedMarket.question} full />
              <Detail label="CATEGORY"  value={selectedMarket.category ?? '—'} />
              <Detail label="LIQUIDITY" value={`$${selectedMarket.liquidity.toLocaleString()}`} />
              <Detail label="VOLUME"    value={`$${selectedMarket.volume.toLocaleString()}`} />
              <Detail
                label="ODDS"
                value={
                  selectedMarket.outcomePrices.length >= 2
                    ? `YES ${(selectedMarket.outcomePrices[0] * 100).toFixed(1)}% / NO ${(selectedMarket.outcomePrices[1] * 100).toFixed(1)}%`
                    : '—'
                }
              />
              <Detail
                label="END DATE"
                value={selectedMarket.endDate
                  ? new Date(selectedMarket.endDate).toLocaleDateString()
                  : '—'}
              />
            </div>
          </MatrixCard>
        ) : (
          <div className="border border-matrix-border-primary p-4 text-center">
            <span className="text-matrix-muted text-xs font-mono">
              [SELECT A MARKET TO VIEW DETAILS]
            </span>
          </div>
        )}
      </div>
    </div>
  )
}

interface DetailProps {
  label: string
  value: string
  full?: boolean
}

function Detail({ label, value, full = false }: DetailProps) {
  return (
    <div className={full ? 'col-span-2' : ''}>
      <span className="text-matrix-muted text-xs font-mono uppercase tracking-wider">{label}: </span>
      <span className="text-matrix-primary text-xs font-mono">{value}</span>
    </div>
  )
}
