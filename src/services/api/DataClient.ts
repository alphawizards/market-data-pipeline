import { BaseApiClient } from './BaseApiClient'
import type { Position } from '@/types/api'

interface DataPositionsResponse {
  positions: Position[]
}

export class DataClient extends BaseApiClient {
  constructor() {
    super('https://data-api.polymarket.com')
  }

  async getPositions(walletAddress: string): Promise<Position[]> {
    const response = await this.get<DataPositionsResponse>(
      '/positions',
      { user: walletAddress },
      10_000, // 10s cache
    )
    return response.positions ?? []
  }

  async getMarketData(marketId: string): Promise<Record<string, unknown>> {
    return this.get(`/markets/${marketId}`, undefined, 15_000)
  }
}
