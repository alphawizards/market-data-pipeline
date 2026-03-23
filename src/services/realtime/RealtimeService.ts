import ReconnectingWebSocket from 'reconnecting-websocket'
import type { PriceUpdate } from '@/types/api'

type PriceUpdateHandler = (update: PriceUpdate) => void

const WS_URL = 'wss://ws.polymarket.com'

export class RealtimeService {
  private ws: ReconnectingWebSocket | null = null
  private handlers = new Set<PriceUpdateHandler>()
  private subscribedTokenIds = new Set<string>()
  private isConnected = false
  private visibilityHandler: (() => void) | null = null

  connect(): void {
    this.ws = new ReconnectingWebSocket(WS_URL, [], {
      maxRetries: 20,
      reconnectionDelayGrowFactor: 1.5,
      minReconnectionDelay: 1000,
      maxReconnectionDelay: 30_000,
    })

    this.ws.addEventListener('open', () => {
      this.isConnected = true
      // Resubscribe to all tokens after reconnect
      if (this.subscribedTokenIds.size > 0) {
        this.sendSubscribe([...this.subscribedTokenIds])
      }
    })

    this.ws.addEventListener('close', () => {
      this.isConnected = false
    })

    this.ws.addEventListener('message', (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data as string) as {
          method?: string
          params?: { market_id?: string; outcomePrices?: number[]; volume?: number }
        }
        if (data.method === 'market.update' && data.params) {
          const update: PriceUpdate = {
            market_id: data.params.market_id ?? '',
            outcomePrices: data.params.outcomePrices ?? [],
            volume: data.params.volume ?? 0,
            timestamp: Date.now(),
          }
          this.handlers.forEach(h => h(update))
        }
      } catch {
        // Ignore malformed messages
      }
    })

    // Handle tab visibility — reconnect when tab regains focus
    this.visibilityHandler = () => {
      if (!document.hidden && !this.isConnected) this.ws?.reconnect()
    }
    document.addEventListener('visibilitychange', this.visibilityHandler)
  }

  subscribeMarket(tokenIds: string[]): void {
    tokenIds.forEach(id => this.subscribedTokenIds.add(id))
    if (this.isConnected) {
      this.sendSubscribe(tokenIds)
    }
  }

  unsubscribeMarket(tokenIds: string[]): void {
    tokenIds.forEach(id => this.subscribedTokenIds.delete(id))
    if (this.isConnected && this.ws) {
      this.ws.send(JSON.stringify({
        jsonrpc: '2.0',
        method: 'unsubscribe',
        params: { channels: tokenIds.map(id => `market:${id}`) },
        id: Date.now(),
      }))
    }
  }

  on(handler: PriceUpdateHandler): () => void {
    this.handlers.add(handler)
    return () => this.handlers.delete(handler) // returns unsubscribe fn
  }

  disconnect(): void {
    if (this.visibilityHandler) {
      document.removeEventListener('visibilitychange', this.visibilityHandler)
      this.visibilityHandler = null
    }
    this.ws?.close()
    this.ws = null
    this.isConnected = false
    this.handlers.clear()
    this.subscribedTokenIds.clear()
  }

  private sendSubscribe(tokenIds: string[]): void {
    this.ws?.send(JSON.stringify({
      jsonrpc: '2.0',
      method: 'subscribe',
      params: { channels: tokenIds.map(id => `market:${id}`) },
      id: Date.now(),
    }))
  }
}
