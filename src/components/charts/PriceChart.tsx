import { cn } from '@/utils/cn'

interface PriceChartProps {
  data: number[]          // price values 0-1
  height?: number         // default 120
  className?: string
  showCurrentPrice?: boolean
}

export function PriceChart({
  data,
  height = 120,
  className,
  showCurrentPrice = false,
}: PriceChartProps) {
  const width = 400 // internal SVG units; scales with viewBox
  const paddingX = 4
  const paddingY = 4
  const chartWidth  = width - paddingX * 2
  const chartHeight = height - paddingY * 2

  // Normalise data: clamp to [0,1]
  const values = data.map((v) => Math.min(1, Math.max(0, v)))

  // Build polyline points
  const points: string = (() => {
    if (values.length === 0) return ''
    if (values.length === 1) {
      const x = paddingX
      const y = paddingY + chartHeight - values[0] * chartHeight
      return `${x},${y} ${paddingX + chartWidth},${y}`
    }
    return values
      .map((v, i) => {
        const x = paddingX + (i / (values.length - 1)) * chartWidth
        const y = paddingY + chartHeight - v * chartHeight
        return `${x.toFixed(2)},${y.toFixed(2)}`
      })
      .join(' ')
  })()

  // Current price label
  const currentValue = values.length > 0 ? values[values.length - 1] : null
  const labelY =
    currentValue !== null
      ? paddingY + chartHeight - currentValue * chartHeight
      : null

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="none"
      className={cn('w-full bg-matrix-bg', className)}
      style={{ height }}
      aria-label="Price chart"
    >
      {/* Horizontal gridlines at 25%, 50%, 75% */}
      {[0.25, 0.5, 0.75].map((frac) => {
        const y = paddingY + chartHeight - frac * chartHeight
        return (
          <line
            key={frac}
            x1={paddingX}
            y1={y}
            x2={paddingX + chartWidth}
            y2={y}
            stroke="#00ff00"
            strokeOpacity={0.2}
            strokeWidth={0.5}
          />
        )
      })}

      {/* Price line */}
      {points && (
        <polyline
          points={points}
          fill="none"
          stroke="#00ff00"
          strokeWidth={1.5}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      )}

      {/* Current price label */}
      {showCurrentPrice && currentValue !== null && labelY !== null && (
        <text
          x={paddingX + chartWidth - 2}
          y={labelY - 3}
          fill="#00ff00"
          fontSize="8"
          fontFamily="monospace"
          textAnchor="end"
        >
          {(currentValue * 100).toFixed(1)}%
        </text>
      )}

      {/* Empty state */}
      {values.length === 0 && (
        <text
          x={width / 2}
          y={height / 2}
          fill="#666666"
          fontSize="10"
          fontFamily="monospace"
          textAnchor="middle"
          dominantBaseline="middle"
        >
          [NO DATA]
        </text>
      )}
    </svg>
  )
}
