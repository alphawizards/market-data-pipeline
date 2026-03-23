import { MatrixCard } from '@/components/ui/Card'

interface ParamRowProps {
  label: string
  value: string
}

function ParamRow({ label, value }: ParamRowProps) {
  return (
    <p className="text-matrix-primary text-xs font-mono">
      [<span className="text-matrix-muted">{label}</span>: {value}]
    </p>
  )
}

export function StrategyConfigView() {
  return (
    <div className="flex flex-col gap-4 p-4">
      {/* Cards row */}
      <div className="flex flex-col md:flex-row gap-4">
        {/* LLM Prediction */}
        <MatrixCard title="LLM PREDICTION" className="flex-1">
          <div className="flex flex-col gap-2">
            <ParamRow label="MIN CONFIDENCE" value="60%" />
            <ParamRow label="BASE SIZE"      value="5%" />
            <ParamRow label="MAX EXPOSURE"   value="25%" />
            <ParamRow label="SCAN INTERVAL"  value="60s" />
            <ParamRow label="MAX POSITIONS"  value="5" />
          </div>
        </MatrixCard>

        {/* Dip Arbitrage */}
        <MatrixCard title="DIP ARBITRAGE" className="flex-1">
          <div className="flex flex-col gap-2">
            <ParamRow label="SHARES"        value="25" />
            <ParamRow label="SUM TARGET"    value="0.95" />
            <ParamRow label="DIP THRESHOLD" value="30%" />
            <ParamRow label="WINDOW"        value="14min" />
            <ParamRow label="LEG2 TIMEOUT"  value="60s" />
          </div>
        </MatrixCard>
      </div>

      {/* Note */}
      <p className="text-matrix-muted text-xs font-mono">
        [NOTE: PARAMS ARE CONFIGURED IN SERVICES / .ENV — DISPLAY ONLY]
      </p>
    </div>
  )
}
