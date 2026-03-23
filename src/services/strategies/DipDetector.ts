import type { DipSignal } from '@/types/api'

interface PricePoint {
  price: number
  timestamp: number
}

const SLIDING_WINDOW_MS = 10_000   // 10 second window
const DIP_THRESHOLD = 0.30         // 30% drop
const MIN_PRICE_POINTS = 3         // Need at least 3 data points

export class DipDetector {
  private priceHistory = new Map<string, PricePoint[]>()

  addPricePoint(tokenId: string, price: number, timestamp = Date.now()): void {
    const history = this.priceHistory.get(tokenId) ?? []
    history.push({ price, timestamp })
    this.priceHistory.set(tokenId, history)
    this.pruneOldPoints(tokenId, timestamp)
  }

  detectDip(tokenId: string): DipSignal | null {
    const history = this.priceHistory.get(tokenId)
    if (!history || history.length < MIN_PRICE_POINTS) return null

    const now = Date.now()
    const windowStart = now - SLIDING_WINDOW_MS
    const windowPoints = history.filter(p => p.timestamp >= windowStart)
    if (windowPoints.length < MIN_PRICE_POINTS) return null

    const peakPrice = Math.max(...windowPoints.map(p => p.price))
    const currentPrice = windowPoints[windowPoints.length - 1]!.price

    if (peakPrice === 0) return null

    const dropPercent = (peakPrice - currentPrice) / peakPrice
    if (dropPercent < DIP_THRESHOLD) return null

    return {
      tokenId,
      side: currentPrice < 0.5 ? 'down' : 'up',
      currentPrice,
      peakPrice,
      dropPercent,
      timestamp: now,
    }
  }

  clearHistory(tokenId: string): void {
    this.priceHistory.delete(tokenId)
  }

  clearAll(): void {
    this.priceHistory.clear()
  }

  private pruneOldPoints(tokenId: string, now: number): void {
    const history = this.priceHistory.get(tokenId)
    if (!history) return
    const cutoff = now - SLIDING_WINDOW_MS * 2 // Keep 2x window for peak detection
    const pruned = history.filter(p => p.timestamp >= cutoff)
    this.priceHistory.set(tokenId, pruned)
  }
}
