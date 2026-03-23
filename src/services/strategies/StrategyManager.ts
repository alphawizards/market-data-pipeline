import type { BaseStrategy } from './BaseStrategy'
import type { StrategyStats } from '@/types/api'
import type { ActivityLogger } from '@/services/trading/ActivityLogger'

export class StrategyManager {
  private strategies = new Map<string, BaseStrategy>()

  constructor(
    private readonly logger: ActivityLogger,
  ) {}

  registerStrategy(strategy: BaseStrategy): void {
    this.strategies.set(strategy.name, strategy)
    this.logger.info('system', `Strategy registered: ${strategy.name}`)
  }

  unregisterStrategy(name: string): void {
    this.strategies.delete(name)
  }

  async enableStrategy(name: string, capitalUsdc: number): Promise<void> {
    const strategy = this.strategies.get(name)
    if (!strategy) {
      this.logger.warn('system', `Strategy not found: ${name}`)
      return
    }
    await strategy.initialize()
    strategy.enabled = true
    await strategy.start(capitalUsdc)
    this.logger.info('system', `Strategy started: ${name}`)
  }

  async disableStrategy(name: string): Promise<void> {
    const strategy = this.strategies.get(name)
    if (!strategy) return
    await strategy.stop()
    strategy.enabled = false
    this.logger.info('system', `Strategy stopped: ${name}`)
  }

  async disableAll(): Promise<void> {
    const stops = [...this.strategies.values()]
      .filter(s => s.enabled)
      .map(s => this.disableStrategy(s.name))
    await Promise.allSettled(stops)
    this.logger.warn('system', 'All strategies disabled')
  }

  async emergencyStop(): Promise<void> {
    await this.disableAll()
    this.logger.error('system', 'EMERGENCY STOP ACTIVATED')
  }

  getStats(): StrategyStats[] {
    return [...this.strategies.values()].map(s => s.getStats())
  }

  getStrategy(name: string): BaseStrategy | undefined {
    return this.strategies.get(name)
  }

  getRegisteredStrategies(): string[] {
    return [...this.strategies.keys()]
  }
}
