import { cn } from '@/utils/cn'

interface HeaderProps {
  address: string | null
  balance: number
  isConnected: boolean
  llmEnabled: boolean
  arbEnabled: boolean
}

function truncateAddress(addr: string): string {
  if (addr.length <= 12) return addr
  return `${addr.slice(0, 6)}...${addr.slice(-4)}`
}

export function Header({ address, balance, isConnected, llmEnabled, arbEnabled }: HeaderProps) {
  return (
    <header className="h-12 bg-matrix-bg border-b border-matrix-border-primary flex items-center px-4 gap-4 font-mono w-full shrink-0">
      {/* Left: title */}
      <span className="text-matrix-primary text-sm uppercase tracking-wider matrix-text-glow whitespace-nowrap">
        [POLYMARKET TERMINAL v1.0]
      </span>

      {/* Center: wallet status */}
      <div className="flex-1 flex justify-center items-center gap-2">
        <span
          className={cn(
            'w-2 h-2 rounded-full',
            isConnected ? 'bg-matrix-primary' : 'bg-matrix-error',
          )}
        />
        <span
          className={cn(
            'text-xs uppercase tracking-wider',
            isConnected ? 'text-matrix-primary' : 'text-matrix-error',
          )}
        >
          {isConnected && address ? truncateAddress(address) : 'NOT CONNECTED'}
        </span>
      </div>

      {/* Right: balance + strategy indicators */}
      <div className="flex items-center gap-4 shrink-0">
        <span className="text-matrix-primary text-xs">
          ${balance.toFixed(2)}
        </span>
        <span
          className={cn(
            'text-xs uppercase',
            llmEnabled ? 'text-matrix-primary' : 'text-matrix-error',
          )}
        >
          LLM: {llmEnabled ? 'ON' : 'OFF'}
        </span>
        <span
          className={cn(
            'text-xs uppercase',
            arbEnabled ? 'text-matrix-primary' : 'text-matrix-error',
          )}
        >
          ARBI: {arbEnabled ? 'ON' : 'OFF'}
        </span>
      </div>
    </header>
  )
}
