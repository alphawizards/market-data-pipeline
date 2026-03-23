import { BaseApiClient } from './BaseApiClient'
import type { Order, OrderResponse } from '@/types/api'
import { TradingError, ErrorType } from '@/types/api'

// Singleton order rate limit state
const orderRateState = { minute: [] as number[], hour: [] as number[] }

export class CLOBClient extends BaseApiClient {
  constructor() {
    super('https://clob.polymarket.com')
  }

  private checkOrderRateLimits(): void {
    const now = Date.now()
    orderRateState.minute = orderRateState.minute.filter(t => t > now - 60_000)
    orderRateState.hour = orderRateState.hour.filter(t => t > now - 3_600_000)

    if (orderRateState.minute.length >= 10) {
      throw new TradingError('Order rate limit: 10/minute exceeded', ErrorType.API_RATE_LIMIT)
    }
    if (orderRateState.hour.length >= 50) {
      throw new TradingError('Order rate limit: 50/hour exceeded', ErrorType.API_RATE_LIMIT)
    }

    orderRateState.minute.push(now)
    orderRateState.hour.push(now)
  }

  async placeOrder(order: Order): Promise<OrderResponse> {
    this.checkOrderRateLimits()
    return this.post<OrderResponse>('/order', order)
  }

  async cancelOrder(orderId: string): Promise<void> {
    await this.post(`/cancel`, { orderId })
  }

  async cancelAllOrders(tokenId: string): Promise<void> {
    await this.post(`/cancel-all`, { tokenId })
  }

  async getOrderBook(tokenId: string): Promise<{ bids: Array<{price: number; size: number}>; asks: Array<{price: number; size: number}> }> {
    return this.get(`/book`, { token_id: tokenId }, 5_000)
  }
}
