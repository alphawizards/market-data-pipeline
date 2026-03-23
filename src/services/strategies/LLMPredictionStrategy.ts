import { BaseStrategy } from './BaseStrategy'
import type { AutoTradingEngine } from '@/services/trading/AutoTradingEngine'
import type { ActivityLogger } from '@/services/trading/ActivityLogger'
import type { StrategyStats } from '@/types/api'

export class LLMPredictionStrategy extends BaseStrategy {
  readonly name = 'LLM Prediction'
  readonly strategyType = 'ai' as const

  private tradesExecuted = 0
  private totalPnl = 0
  private lastTradeTime: Date | null = null
  private startTime: Date | null = null

  constructor(
    private readonly engine: AutoTradingEngine,
    private readonly logger: ActivityLogger,
  ) {
    super()
  }

  async initialize(): Promise<void> {
    this.logger.info('system', 'LLM Prediction Strategy initialized')
  }

  async start(capitalUsdc: number): Promise<void> {
    this.enabled = true
    this.startTime = new Date()
    this.engine.start(capitalUsdc)
    this.logger.info('system', `LLM Prediction Strategy started with $${capitalUsdc.toFixed(2)} USDC`)
  }

  async stop(): Promise<void> {
    this.enabled = false
    this.engine.stop()
    this.logger.info('system', 'LLM Prediction Strategy stopped')
  }

  getStats(): StrategyStats {
    return {
      name: this.name,
      enabled: this.enabled,
      tradesExecuted: this.tradesExecuted,
      winRate: null,
      pnl: this.totalPnl,
      lastTradeTime: this.lastTradeTime,
      status: this.enabled ? 'running' : 'idle',
    }
  }

  /** Returns when the strategy was started, or null if not yet started. */
  getStartTime(): Date | null {
    return this.startTime
  }

  /** Called by TradingService/PositionManager to update stats (optional integration point) */
  recordTrade(pnl: number): void {
    this.tradesExecuted++
    this.totalPnl += pnl
    this.lastTradeTime = new Date()
  }
}
