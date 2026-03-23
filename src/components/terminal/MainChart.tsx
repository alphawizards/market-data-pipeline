import { useState } from 'react'
import { cn } from '@/utils/cn'
import { PriceChart } from '@/components/charts/PriceChart'
import type { Market } from '@/types/api'

interface MainChartProps {
  markets: Market[]
  selectedMarketId: string | null
  onSelectMarket: (id: string) => void
  priceData: number[]
}

const TIME_RANGES = ['1H', '6H', '24H'] as const
type TimeRange = typeof TIME_RANGES[number]

export function MainChart({ markets, selectedMarketId, onSelectMarket, priceData }: MainChartProps) {
  const [timeRange, setTimeRange] = useState<TimeRange>('1H')

  const selectedMarket = markets.find((m) => m.id === selectedMarketId) ?? null

  return (
    <div className="flex flex-col gap-2 border border-matrix-border-primary bg-matrix-bg-secondary p-3">
      {/* Controls row */}
      <div className="flex items-center gap-3 flex-wrap">
        {/* Market selector */}
        <select
          value={selectedMarketId ?? ''}
          onChange={(e) => onSelectMarket(e.target.value)}
          className="bg-matrix-bg text-matrix-primary border border-matrix-border-primary font-mono text-xs px-2 py-1 outline-none focus:ring-1 focus:ring-matrix-primary flex-1 min-w-0"
        >
          <option value="">[SELECT MARKET]</option>
          {markets.map((m) => (
            <option key={m.id} value={m.id}>
              {m.question.length > 60 ? m.question.slice(0, 59) + '…' : m.question}
            </option>
          ))}
        </select>

        {/* Time range buttons */}
        <div className="flex gap-1 shrink-0">
          {TIME_RANGES.map((range) => (
            <button
              key={range}
              onClick={() => setTimeRange(range)}
              className={cn(
                'font-mono text-xs px-2 py-1 border transition-colors duration-100 uppercase',
                timeRange === range
                  ? 'text-black bg-matrix-primary border-matrix-primary'
                  : 'text-matrix-muted border-matrix-muted hover:text-matrix-primary hover:border-matrix-primary',
              )}
            >
              {range}
            </button>
          ))}
        </div>
      </div>

      {/* Title */}
      <p className="text-matrix-primary text-xs font-mono truncate">
        {selectedMarket ? selectedMarket.question : '[SELECT MARKET]'}
      </p>

      {/* Chart */}
      <PriceChart data={priceData} height={120} showCurrentPrice className="w-full" />
    </div>
  )
}
