import { BaseApiClient } from './BaseApiClient'
import type { Market, MarketScanParams } from '@/types/api'

interface GammaMarketsResponse {
  markets: Market[]
  next_cursor?: string
}

export class GammaClient extends BaseApiClient {
  constructor() {
    super('https://gamma-api.polymarket.com')
  }

  async getMarkets(params: MarketScanParams = {}): Promise<Market[]> {
    const response = await this.get<GammaMarketsResponse>(
      '/markets',
      { active: true, closed: false, limit: 100, ...params },
      30_000, // 30s cache
    )
    return response.markets ?? (response as unknown as Market[])
  }

  async getMarket(id: string): Promise<Market> {
    return this.get<Market>(`/markets/${id}`, undefined, 15_000)
  }
}
