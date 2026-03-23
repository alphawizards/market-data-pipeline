import { BaseApiClient } from './BaseApiClient'
import type { Order, OrderResponse } from '@/types/api'
import { TradingError, ErrorType } from '@/types/api'

export class CLOBClient extends BaseApiClient {
  private orderCount: { minute: number[]; hour: number[] } = { minute: [], hour: [] }

  constructor() {
    super('https://clob.polymarket.com')
  }

  private checkOrderRateLimits(): void {
    const now = Date.now()
    this.orderCount.minute = this.orderCount.minute.filter(t => t > now - 60_000)
    this.orderCount.hour = this.orderCount.hour.filter(t => t > now - 3_600_000)

    if (this.orderCount.minute.length >= 10) {
      throw new TradingError('Order rate limit: 10/minute exceeded', ErrorType.API_RATE_LIMIT)
    }
    if (this.orderCount.hour.length >= 50) {
      throw new TradingError('Order rate limit: 50/hour exceeded', ErrorType.API_RATE_LIMIT)
    }

    this.orderCount.minute.push(now)
    this.orderCount.hour.push(now)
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
