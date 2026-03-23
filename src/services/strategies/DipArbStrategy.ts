import { BaseStrategy } from './BaseStrategy'
import type { DipDetector } from './DipDetector'
import type { TradingService } from '@/services/trading/TradingService'
import type { RealtimeService } from '@/services/realtime/RealtimeService'
import type { WalletService } from '@/services/wallet/WalletService'
import type { ActivityLogger } from '@/services/trading/ActivityLogger'
import type { StrategyStats, DipRoundState, PriceUpdate } from '@/types/api'

// ── Critical Parameters ──────────────────────────────────────────────
const SHARES = 25
const SUM_TARGET = 0.95
const ORDER_TYPE = 'FOK' as const
/** How many minutes of markets to subscribe to (active markets window) */
export const WINDOW_MINUTES = 14
const LEG2_TIMEOUT_SECONDS = 60
const AUTO_MERGE = true
const AUTO_ROTATE = true
/** Crypto-price markets to monitor */
export const UNDERLYINGS = ['ETH', 'BTC', 'SOL', 'XRP'] as const

export class DipArbStrategy extends BaseStrategy {
  readonly name = 'Dip Arbitrage'
  readonly strategyType = 'arbitrage' as const

  private capitalUsdc = 0
  private tradesExecuted = 0
  private totalPnl = 0
  private lastTradeTime: Date | null = null

  private activeRounds = new Map<string, DipRoundState>()
  private roundTimeouts = new Map<string, ReturnType<typeof setTimeout>>()
  private unsubscribePriceHandler: (() => void) | null = null
  private subscribedMarketIds = new Set<string>()

  /** Maps tokenId -> marketId for reverse lookups */
  private tokenToMarket = new Map<string, string>()
  /** Maps marketId -> [tokenId0, tokenId1] */
  private marketTokens = new Map<string, [string, string]>()
  /** Latest price per tokenId */
  private latestPrices = new Map<string, number>()

  constructor(
    private readonly tradingService: TradingService,
    private readonly realtimeService: RealtimeService,
    private readonly dipDetector: DipDetector,
    private readonly walletService: WalletService,
    private readonly logger: ActivityLogger,
  ) {
    super()
  }

  async initialize(): Promise<void> {
    this.logger.info('system', 'Dip Arbitrage Strategy ready')
  }

  async start(capitalUsdc: number): Promise<void> {
    this.enabled = true
    this.capitalUsdc = capitalUsdc

    // Subscribe to price updates
    this.unsubscribePriceHandler = this.realtimeService.on((update: PriceUpdate) => {
      this.handlePriceUpdate(update)
    })

    this.logger.info('system', `Dip Arbitrage Strategy started with $${capitalUsdc.toFixed(2)} USDC`)
  }

  async stop(): Promise<void> {
    this.enabled = false

    // Clear all round timeouts
    for (const timeout of this.roundTimeouts.values()) {
      clearTimeout(timeout)
    }
    this.roundTimeouts.clear()
    this.activeRounds.clear()

    // Unsubscribe from price feed
    if (this.unsubscribePriceHandler) {
      this.unsubscribePriceHandler()
      this.unsubscribePriceHandler = null
    }

    // Unsubscribe all markets
    if (this.subscribedMarketIds.size > 0) {
      const allTokenIds: string[] = []
      for (const marketId of this.subscribedMarketIds) {
        const tokens = this.marketTokens.get(marketId)
        if (tokens) allTokenIds.push(...tokens)
      }
      if (allTokenIds.length > 0) {
        this.realtimeService.unsubscribeMarket(allTokenIds)
      }
      this.subscribedMarketIds.clear()
    }

    // Clear detector state
    this.dipDetector.clearAll()
    this.tokenToMarket.clear()
    this.marketTokens.clear()
    this.latestPrices.clear()

    this.logger.info('system', 'Dip Arbitrage Strategy stopped')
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

  /** Returns the capital allocated to this strategy. */
  getCapital(): number {
    return this.capitalUsdc
  }

  /** Register a market for monitoring. Called externally to feed markets into the strategy. */
  registerMarket(marketId: string, tokenIds: [string, string]): void {
    this.marketTokens.set(marketId, tokenIds)
    this.tokenToMarket.set(tokenIds[0], marketId)
    this.tokenToMarket.set(tokenIds[1], marketId)
    this.subscribedMarketIds.add(marketId)
    this.realtimeService.subscribeMarket(tokenIds)
  }

  // ── Private ─────────────────────────────────────────────────────────

  private handlePriceUpdate(update: PriceUpdate): void {
    if (!this.enabled) return

    const marketId = update.market_id
    const tokens = this.marketTokens.get(marketId)
    if (!tokens) return

    // Store latest prices and feed detector
    const now = Date.now()
    for (let i = 0; i < tokens.length && i < update.outcomePrices.length; i++) {
      const tokenId = tokens[i]!
      const price = update.outcomePrices[i]!
      this.latestPrices.set(tokenId, price)
      this.dipDetector.addPricePoint(tokenId, price, now)

      try {
        this.detectAndAct(tokenId, marketId, price)
      } catch (err) {
        this.logger.error('trade', `DipArb detectAndAct error: ${String(err)}`)
      }
    }
  }

  private detectAndAct(tokenId: string, marketId: string, currentPrice: number): void {
    const existingRound = this.activeRounds.get(marketId)

    if (existingRound) {
      // We already have Leg 1 — check if we can execute Leg 2
      if (existingRound.leg2Executed) return

      // Determine the complementary token
      const tokens = this.marketTokens.get(marketId)
      if (!tokens) return

      const complementaryTokenId = tokens[0] === existingRound.leg1TokenId ? tokens[1] : tokens[0]
      if (tokenId !== complementaryTokenId) return

      const leg1Price = existingRound.leg1Price ?? 0
      if (leg1Price + currentPrice <= SUM_TARGET) {
        void this.executeLeg2(existingRound, complementaryTokenId!, currentPrice)
      }
      return
    }

    // No active round — try to detect a dip
    const signal = this.dipDetector.detectDip(tokenId)
    if (!signal) return

    void this.executeLeg1(signal.tokenId, marketId, signal.currentPrice)
  }

  private async executeLeg1(tokenId: string, marketId: string, price: number): Promise<void> {
    // Prevent duplicate round creation
    if (this.activeRounds.has(marketId)) return
    // Insert sentinel BEFORE any await to prevent concurrent Leg 1
    const sentinel: DipRoundState = {
      marketId,
      leg1Executed: false,
      leg2Executed: false,
      startTime: Date.now(),
    }
    this.activeRounds.set(marketId, sentinel)

    try {
      this.logger.info('trade', `DipArb Leg 1: BUY ${SHARES} shares @ $${price.toFixed(4)} [market ${marketId}]`)

      const result = await this.tradingService.placeFOK(tokenId, 'BUY', price, SHARES)

      // Update sentinel with actual fill data
      sentinel.leg1Executed = true
      sentinel.leg1TokenId = tokenId
      sentinel.leg1Price = price
      sentinel.leg1OrderId = result.order_id
      sentinel.leg1ExecutionTime = Date.now()

      this.tradesExecuted++
      this.lastTradeTime = new Date()

      // Start Leg 2 timeout
      const timeout = setTimeout(() => {
        const r = this.activeRounds.get(marketId)
        if (r && !r.leg2Executed) {
          this.logger.warn('trade', `DipArb Leg 2 timeout after ${LEG2_TIMEOUT_SECONDS}s [market ${marketId}]`)
          this.activeRounds.delete(marketId)
          this.roundTimeouts.delete(marketId)
        }
      }, LEG2_TIMEOUT_SECONDS * 1000)
      this.roundTimeouts.set(marketId, timeout)
    } catch (err) {
      this.activeRounds.delete(marketId) // clean up sentinel
      this.logger.error('trade', `DipArb Leg 1 failed [market ${marketId}]: ${String(err)}`)
    }
  }

  private async executeLeg2(round: DipRoundState, tokenId: string, price: number): Promise<void> {
    const { marketId } = round
    round.leg2Executed = true // sentinel — prevent concurrent Leg 2

    try {
      this.logger.info('trade', `DipArb Leg 2: BUY ${SHARES} shares @ $${price.toFixed(4)} [market ${marketId}]`)

      const result = await this.tradingService.placeFOK(tokenId, 'BUY', price, SHARES)

      round.leg2Executed = true
      round.leg2TokenId = tokenId
      round.leg2Price = price
      round.leg2OrderId = result.order_id

      this.tradesExecuted++
      this.lastTradeTime = new Date()

      // Clear Leg 2 timeout
      const timeout = this.roundTimeouts.get(marketId)
      if (timeout) {
        clearTimeout(timeout)
        this.roundTimeouts.delete(marketId)
      }

      // Calculate P&L: bought both sides for (leg1Price + leg2Price), merge to $1
      const costBasis = (round.leg1Price ?? 0) + price
      const profit = (1 - costBasis) * SHARES
      this.totalPnl += profit

      this.logger.info('trade', `DipArb round complete [market ${marketId}]: cost=$${costBasis.toFixed(4)}, profit=$${profit.toFixed(2)}`)

      // Auto-merge if enabled
      if (AUTO_MERGE) {
        try {
          await this.walletService.mergePositions(marketId, SHARES)
          this.logger.info('trade', `DipArb merged positions [market ${marketId}]`)
        } catch (mergeErr) {
          this.logger.error('trade', `DipArb merge failed [market ${marketId}]: ${String(mergeErr)}`)
        }
      }

      // Clean up round
      this.activeRounds.delete(marketId)

      // Auto-rotate: unsubscribe filled market, allowing new subscriptions
      if (AUTO_ROTATE) {
        const tokens = this.marketTokens.get(marketId)
        if (tokens) {
          this.realtimeService.unsubscribeMarket([...tokens])
          this.dipDetector.clearHistory(tokens[0])
          this.dipDetector.clearHistory(tokens[1])
          this.tokenToMarket.delete(tokens[0])
          this.tokenToMarket.delete(tokens[1])
          this.marketTokens.delete(marketId)
          this.subscribedMarketIds.delete(marketId)
        }
      }
    } catch (err) {
      round.leg2Executed = false // revert so round can be retried
      this.logger.error('trade', `DipArb Leg 2 failed [market ${marketId}]: ${String(err)}`)
    }
  }
}
