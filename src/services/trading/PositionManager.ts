import type { Position, PnLResult, AutoSellConfig } from '@/types/api'
import type { DataClient } from '@/services/api/DataClient'
import type { TradingService } from './TradingService'
import type { ActivityLogger } from './ActivityLogger'

const DEFAULT_AUTO_SELL: AutoSellConfig = {
  enabled: true,
  lossThreshold: 0.15,          // 15% loss
  profitThreshold: 0.30,        // 30% profit
  oddsMovementThreshold: 0.15,  // 15% odds shift
  maxHoldTime: 24 * 60 * 60 * 1000, // 24 hours
}

export class PositionManager {
  private monitorInterval: ReturnType<typeof setInterval> | null = null
  private autoSellConfig: AutoSellConfig = DEFAULT_AUTO_SELL

  constructor(
    private readonly dataClient: DataClient,
    private readonly tradingService: TradingService,
    private readonly logger: ActivityLogger,
    private readonly walletAddress: () => string | null,
  ) {}

  async getActivePositions(): Promise<Position[]> {
    const address = this.walletAddress()
    if (!address) return []
    return this.dataClient.getPositions(address)
  }

  calculatePnL(position: Position): PnLResult {
    const currentPrice = position.curPrice ?? position.avgPrice
    const cash = (currentPrice - position.avgPrice) * position.size
    const percent = position.avgPrice > 0
      ? (currentPrice - position.avgPrice) / position.avgPrice
      : 0
    return { cash, percent }
  }

  checkAutoSellConditions(position: Position): boolean {
    const config = position.autoSellSettings ?? this.autoSellConfig
    if (!config.enabled) return false

    const pnl = this.calculatePnL(position)

    // 30% profit target
    if (pnl.percent >= config.profitThreshold) {
      this.logger.info('trade', `Auto-sell: profit target hit ${(pnl.percent * 100).toFixed(1)}% for ${position.title}`)
      return true
    }

    // 15% stop loss
    if (pnl.percent <= -config.lossThreshold) {
      this.logger.warn('trade', `Auto-sell: stop loss hit ${(pnl.percent * 100).toFixed(1)}% for ${position.title}`)
      return true
    }

    // 15% odds movement
    const currentPrice = position.curPrice ?? position.avgPrice
    const oddsChange = Math.abs(currentPrice - position.avgPrice) / position.avgPrice
    if (oddsChange >= config.oddsMovementThreshold) {
      this.logger.warn('trade', `Auto-sell: odds shift ${(oddsChange * 100).toFixed(1)}% for ${position.title}`)
      return true
    }

    // 24h max hold
    if (position.entryTime) {
      const holdTime = Date.now() - position.entryTime.getTime()
      if (holdTime >= config.maxHoldTime) {
        this.logger.warn('trade', `Auto-sell: max hold time reached for ${position.title}`)
        return true
      }
    }

    return false
  }

  async executeSell(position: Position): Promise<void> {
    const tokenId = position.asset ?? position.tokenId
    if (!tokenId) {
      this.logger.error('trade', `Cannot sell: no tokenId for ${position.title}`)
      return
    }
    const currentPrice = position.curPrice ?? position.avgPrice
    await this.tradingService.placeFOK(tokenId, 'SELL', currentPrice, position.size)
    this.logger.info('trade', `Sold position: ${position.title} @ $${currentPrice.toFixed(4)}`)
  }

  async manualSell(tokenId: string): Promise<void> {
    const positions = await this.getActivePositions()
    const position = positions.find(p => (p.asset === tokenId) || (p.tokenId === tokenId))
    if (!position) {
      this.logger.warn('trade', `Manual sell: no position found for ${tokenId}`)
      return
    }
    await this.executeSell(position)
  }

  startMonitoring(intervalMs = 30_000): void {
    this.stopMonitoring()
    this.monitorInterval = setInterval(async () => {
      try {
        const positions = await this.getActivePositions()
        for (const position of positions) {
          if (this.checkAutoSellConditions(position)) {
            await this.executeSell(position).catch(err => {
              this.logger.error('trade', `Auto-sell failed: ${String(err)}`)
            })
          }
        }
      } catch (err) {
        this.logger.error('system', `Position monitoring error: ${String(err)}`)
      }
    }, intervalMs)
  }

  stopMonitoring(): void {
    if (this.monitorInterval !== null) {
      clearInterval(this.monitorInterval)
      this.monitorInterval = null
    }
  }

  updateAutoSellConfig(config: Partial<AutoSellConfig>): void {
    this.autoSellConfig = { ...this.autoSellConfig, ...config }
  }
}
