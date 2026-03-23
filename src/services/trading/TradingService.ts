import type { Order, OrderResponse, OrderType, OrderSide } from '@/types/api'
import { TradingError, ErrorType } from '@/types/api'
import type { CLOBClient } from '@/services/api/CLOBClient'
import type { ActivityLogger } from './ActivityLogger'
import type { WalletService } from '@/services/wallet/WalletService'

const MAX_SLIPPAGE = 0.02 // 2%

export class TradingService {
  constructor(
    private readonly clobClient: CLOBClient,
    private readonly walletService: WalletService,
    private readonly logger: ActivityLogger,
  ) {}

  async placeOrder(
    tokenId: string,
    side: OrderSide,
    price: number,
    size: number,
    type: OrderType = 'GTC',
  ): Promise<OrderResponse> {
    // CRITICAL: Cancel all buy orders before placing a sell
    if (side === 'SELL') {
      const conn = this.walletService.getConnection()
      if (!conn) throw new TradingError('No wallet connected', ErrorType.WALLET)
      await this.clobClient.cancelAllOrders(tokenId)
      this.logger.info('trade', `Cancelled open orders for ${tokenId} before sell`)
    }

    // Apply neg-risk share adjustment for buy orders
    const adjustedSize = side === 'BUY'
      ? size * (1 - 0.005 * Math.min(price, 1 - price))
      : size

    // Apply slippage tolerance
    const slippageAdjustedPrice = side === 'BUY'
      ? price * (1 + MAX_SLIPPAGE)
      : price * (1 - MAX_SLIPPAGE)

    const flooredSize = Math.floor(adjustedSize)
    const order: Order = {
      token_id: tokenId,
      price: slippageAdjustedPrice,
      size: flooredSize, // whole shares
      side,
      type,
    }

    this.logger.info('trade', `Placing ${type} ${side} order: ${flooredSize} shares @ $${slippageAdjustedPrice.toFixed(4)}`)

    const result = await this.clobClient.placeOrder(order)

    if (!result.success) {
      this.logger.error('trade', `Order failed: ${result.error ?? 'unknown error'}`)
      throw new TradingError(result.error ?? 'Order placement failed', ErrorType.TRADING)
    }

    this.logger.info('trade', `Order placed: ${result.order_id ?? result.transaction_hash}`)
    return result
  }

  async placeFOK(tokenId: string, side: OrderSide, price: number, size: number): Promise<OrderResponse> {
    return this.placeOrder(tokenId, side, price, size, 'FOK')
  }

  async placeFAK(tokenId: string, side: OrderSide, price: number, size: number): Promise<OrderResponse> {
    return this.placeOrder(tokenId, side, price, size, 'FAK')
  }

  async placeGTC(tokenId: string, side: OrderSide, price: number, size: number): Promise<OrderResponse> {
    return this.placeOrder(tokenId, side, price, size, 'GTC')
  }

  async cancelAllOrders(tokenId: string): Promise<void> {
    await this.clobClient.cancelAllOrders(tokenId)
    this.logger.info('trade', `All orders cancelled for token ${tokenId}`)
  }
}
