import type { StrategyStats } from '@/types/api'

export type StrategyType = 'mechanical' | 'ai' | 'arbitrage'

export abstract class BaseStrategy {
  abstract readonly name: string
  abstract readonly strategyType: StrategyType
  enabled = false

  abstract initialize(): Promise<void>
  abstract start(capitalUsdc: number): Promise<void>
  abstract stop(): Promise<void>
  abstract getStats(): StrategyStats
}
