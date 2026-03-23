import type { Market } from '@/types/api'
import type { MarketScanner } from './MarketScanner'
import type { OpenRouterService } from '@/services/llm/OpenRouterService'
import type { TradingService } from './TradingService'
import type { PositionManager } from './PositionManager'
import type { ActivityLogger } from './ActivityLogger'

const SCAN_INTERVAL_MS = 60_000 // 60 seconds
const MIN_CONFIDENCE = 0.60
const BASE_SIZE_PERCENT = 0.05
const CONFIDENCE_MULTIPLIER = 2.0
const MAX_POSITION_PERCENT = 0.10
const MAX_OPEN_POSITIONS = 5
const MAX_CAPITAL_EXPOSURE = 0.25

export class AutoTradingEngine {
  private scanTimer: ReturnType<typeof setInterval> | null = null
  private isRunning = false
  private isCycleRunning = false
  private totalCapital = 0

  constructor(
    private readonly scanner: MarketScanner,
    private readonly llm: OpenRouterService,
    private readonly tradingService: TradingService,
    private readonly positionManager: PositionManager,
    private readonly logger: ActivityLogger,
  ) {}

  start(capitalUsdc: number): void {
    if (this.isRunning) return
    this.totalCapital = capitalUsdc
    this.isRunning = true
    this.positionManager.startMonitoring()
    this.logger.info('system', `Auto-trading started. Capital: $${capitalUsdc.toFixed(2)}`)
    // Run immediately then on interval
    void this.executeCycle()
    this.scanTimer = setInterval(() => void this.executeCycle(), SCAN_INTERVAL_MS)
  }

  stop(): void {
    if (!this.isRunning) return
    if (this.scanTimer !== null) {
      clearInterval(this.scanTimer)
      this.scanTimer = null
    }
    this.positionManager.stopMonitoring()
    this.isRunning = false
    this.logger.info('system', 'Auto-trading stopped')
  }

  async executeCycle(): Promise<void> {
    if (this.isCycleRunning) return
    this.isCycleRunning = true
    try {
      this.logger.info('market', 'Starting market scan cycle...')

      // Check position limits before scanning
      const activePositions = await this.positionManager.getActivePositions()
      if (activePositions.length >= MAX_OPEN_POSITIONS) {
        this.logger.info('market', `Max positions (${MAX_OPEN_POSITIONS}) reached, skipping scan`)
        return
      }

      // Check capital exposure
      const totalExposure = activePositions.reduce((sum, p) => sum + p.avgPrice * p.size, 0)
      if (totalExposure / this.totalCapital >= MAX_CAPITAL_EXPOSURE) {
        this.logger.info('market', `Capital exposure ${((totalExposure / this.totalCapital) * 100).toFixed(1)}% at limit`)
        return
      }

      const newMarkets = await this.scanner.scanNewMarkets()
      const eligible = this.scanner.filterEligibleMarkets(newMarkets)

      this.logger.info('market', `Found ${eligible.length} eligible markets`)

      // Analyze top 3 eligible markets (cost control)
      const topMarkets = eligible
        .sort((a, b) => this.scanner.scoreMarket(b) - this.scanner.scoreMarket(a))
        .slice(0, 3)

      for (const market of topMarkets) {
        this.scanner.markScanned(market.id)
        await this.analyzeAndTrade(market)
      }
    } catch (err) {
      this.logger.error('system', `Scan cycle error: ${String(err)}`)
    } finally {
      this.isCycleRunning = false
    }
  }

  private async analyzeAndTrade(market: Market): Promise<void> {
    try {
      this.logger.info('llm', `Analyzing: "${market.question}"`)
      const prediction = await this.llm.analyzeMarket(market)

      if (prediction.confidence < MIN_CONFIDENCE) {
        this.logger.info('llm', `Low confidence ${(prediction.confidence * 100).toFixed(0)}% — skipping ${market.question.slice(0, 50)}`)
        return
      }

      // Position sizing: 5% base, scaled by confidence, max 10%
      const sizePercent = Math.min(
        MAX_POSITION_PERCENT,
        BASE_SIZE_PERCENT * (1 + (prediction.confidence - 0.5) * CONFIDENCE_MULTIPLIER * 2),
      )
      const sizeUsdc = this.totalCapital * sizePercent

      // Determine which side to buy
      const yesIndex = 0
      const noIndex = 1
      const outcomeIndex = prediction.predictedOutcome === 'yes' ? yesIndex : noIndex
      const tokenId = market.clobTokenIds[outcomeIndex]
      const price = market.outcomePrices[outcomeIndex]

      if (!tokenId || price === undefined) {
        this.logger.warn('trade', `Missing token data for ${market.question.slice(0, 50)}`)
        return
      }

      const shares = Math.floor(sizeUsdc / price)
      if (shares < 1) {
        this.logger.warn('trade', `Position too small: ${sizeUsdc.toFixed(2)} USDC at $${price.toFixed(4)}`)
        return
      }

      this.logger.info('trade',
        `Trading: ${prediction.predictedOutcome.toUpperCase()} @ ${(prediction.confidence * 100).toFixed(0)}% confidence — ${shares} shares @ $${price.toFixed(4)}`,
      )

      await this.tradingService.placeGTC(tokenId, 'BUY', price, shares)
    } catch (err) {
      this.logger.error('trade', `Trade error for "${market.question.slice(0, 50)}": ${String(err)}`)
    }
  }

  isActive(): boolean {
    return this.isRunning
  }
}
