import type { Market, MarketScanParams } from '@/types/api'
import type { GammaClient } from '@/services/api/GammaClient'
import type { ActivityLogger } from './ActivityLogger'

const EXCLUDED_CATEGORIES = ['Sports', 'Crypto Price']
const MIN_LIQUIDITY = 2000
const MAX_MARKET_AGE_HOURS = 48
const MIN_ODDS = 0.40
const MAX_ODDS = 0.60
const MAX_SPREAD = 0.05

export class MarketScanner {
  private scannedMarketIds = new Set<string>()
  private lastScanTime = new Date(0)

  constructor(
    private readonly gammaClient: GammaClient,
    private readonly logger: ActivityLogger,
  ) {}

  async scanNewMarkets(): Promise<Market[]> {
    const params: MarketScanParams = {
      active: true,
      closed: false,
      limit: 100,
      sort: 'volume24hr',
      order: 'desc',
    }
    const markets = await this.gammaClient.getMarkets(params)
    const newMarkets = markets.filter(
      m => !this.scannedMarketIds.has(m.id) && new Date(m.createdAt) > this.lastScanTime,
    )
    this.lastScanTime = new Date()
    this.logger.info('market', `Scanned ${markets.length} markets, ${newMarkets.length} new`)
    return newMarkets
  }

  filterEligibleMarkets(markets: Market[]): Market[] {
    return markets.filter(m => {
      if (!m.active || m.closed) return false
      if (!this.isNear5050(m)) return false
      if (m.liquidity < MIN_LIQUIDITY) return false
      if (!this.isRecentEnough(m)) return false
      if (m.category && EXCLUDED_CATEGORIES.includes(m.category)) return false
      if (m.spread !== undefined && m.spread > MAX_SPREAD) return false
      return true
    })
  }

  isNear5050(market: Market): boolean {
    if (market.outcomePrices.length < 2) return false
    const [p1, p2] = market.outcomePrices
    if (p1 === undefined || p2 === undefined) return false
    const avg = (p1 + p2) / 2
    return avg >= MIN_ODDS && avg <= MAX_ODDS
  }

  isRecentEnough(market: Market): boolean {
    const createdAt = new Date(market.createdAt)
    const ageMs = Date.now() - createdAt.getTime()
    return ageMs < MAX_MARKET_AGE_HOURS * 60 * 60 * 1000
  }

  scoreMarket(market: Market): number {
    // Score 0-100: higher is better
    let score = 50
    // Closer to 50/50 odds = higher score
    const [p1 = 0] = market.outcomePrices
    const distanceFrom50 = Math.abs(p1 - 0.5)
    score -= distanceFrom50 * 100

    // Higher volume = higher score
    if (market.volume24hr !== undefined) {
      score += Math.min(20, market.volume24hr / 500)
    }
    // Higher liquidity = higher score
    score += Math.min(20, market.liquidity / 1000)
    // Fresher market = slight boost
    const ageHours = (Date.now() - new Date(market.createdAt).getTime()) / 3_600_000
    score += Math.max(0, 10 - ageHours / 5)

    return Math.max(0, Math.min(100, score))
  }

  markScanned(marketId: string): void {
    if (this.scannedMarketIds.size >= 500) {
      const entries = [...this.scannedMarketIds]
      this.scannedMarketIds = new Set(entries.slice(250))
    }
    this.scannedMarketIds.add(marketId)
  }

  resetScanState(): void {
    this.scannedMarketIds.clear()
    this.lastScanTime = new Date(0)
  }
}
