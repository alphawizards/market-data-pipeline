// Market from Gamma API
export interface Market {
  id: string
  question: string
  outcomes: string[]
  clobTokenIds: string[]
  active: boolean
  closed: boolean
  endDate: string
  createdAt: string
  volume: number
  liquidity: number
  outcomePrices: number[]
  category?: string
  volume24hr?: number
  spread?: number
}

// Position from Data API
export interface Position {
  asset: string
  conditionId: string
  title: string
  size: number
  avgPrice: number
  curPrice?: number
  cashPnl: number
  percentPnl: number
  outcomeIndex: number
  tokenId?: string
  entryTime?: Date
  autoSellSettings?: AutoSellSettings
}

export interface AutoSellSettings {
  profitThreshold: number
  lossThreshold: number
  oddsMovementThreshold: number
  maxHoldTime: number
}

// Order for CLOB API
export type OrderType = 'FOK' | 'FAK' | 'GTC' | 'GTD'
export type OrderSide = 'BUY' | 'SELL'

export interface Order {
  token_id: string
  price: number
  size: number
  side: OrderSide
  type: OrderType
  condition_id?: string
  expiration?: number
}

export interface OrderResponse {
  success: boolean
  order_id?: string
  transaction_hash?: string
  error?: string
  errorCode?: number
}

// Price data from WebSocket
export interface PriceData {
  tokenId: string
  price: number
  timestamp: number
}

export interface PriceUpdate {
  market_id: string
  outcomePrices: number[]
  volume: number
  timestamp?: number
}

// LLM Prediction result
export interface PredictionResult {
  predictedOutcome: 'yes' | 'no'
  confidence: number  // 0-1
  reasoning: string
  sources: string[]
  cost?: number
}

export interface AnalysisRecord {
  marketId: string
  marketQuestion: string
  prediction: PredictionResult
  timestamp: Date
  cost: number
}

// Strategy stats
export interface StrategyStats {
  name: string
  enabled: boolean
  tradesExecuted: number
  winRate: number | null
  pnl: number
  lastTradeTime: Date | null
  status: 'idle' | 'running' | 'error'
}

// Activity logging
export type LogLevel = 'info' | 'warn' | 'error'
export type LogCategory = 'market' | 'trade' | 'llm' | 'wallet' | 'system'

export interface ActivityItem {
  id: string
  type: LogLevel
  category: LogCategory
  message: string
  timestamp: Date
  data?: unknown
}

export interface LogEntry {
  timestamp: Date
  level: LogLevel
  category: LogCategory
  message: string
  data?: unknown
}

// Error classification
export enum ErrorType {
  NETWORK = 'network',
  API_RATE_LIMIT = 'api_rate_limit',
  API_ERROR = 'api_error',
  WALLET = 'wallet',
  TRADING = 'trading',
  LLM = 'llm',
  VALIDATION = 'validation',
  BLOCKCHAIN = 'blockchain'
}

export class TradingError extends Error {
  constructor(
    message: string,
    public readonly type: ErrorType,
    public readonly statusCode?: number
  ) {
    super(message)
    this.name = 'TradingError'
  }
}

// Dip arbitrage types
export interface DipSignal {
  tokenId: string
  side: 'up' | 'down'
  currentPrice: number
  peakPrice: number
  dropPercent: number
  timestamp: number
}

export interface DipRoundState {
  marketId: string
  leg1Executed: boolean
  leg2Executed: boolean
  leg1TokenId?: string
  leg2TokenId?: string
  leg1Price?: number
  leg2Price?: number
  leg1OrderId?: string
  leg2OrderId?: string
  startTime: number
  leg1ExecutionTime?: number
}

// P&L calculation
export interface PnLResult {
  cash: number
  percent: number
}

// Market scan params
export interface MarketScanParams {
  active?: boolean
  closed?: boolean
  limit?: number
  sort?: 'volume24hr' | 'createdAt' | 'liquidity'
  order?: 'asc' | 'desc'
  cursor?: string
}

// Global app settings
export interface RiskSettings {
  betSizePercent: number
  maxConcurrentPositions: number
  maxDailyLossPercent: number
  emergencyStopDrawdown: number
  stopLossPercent: number
  takeProfitPercent: number
  oddsMovementThreshold: number
  maxHoldHours: number
}

export interface AutoSellConfig {
  enabled: boolean
  lossThreshold: number
  profitThreshold: number
  oddsMovementThreshold: number
  maxHoldTime: number
}

export interface ScanningConfig {
  enabled: boolean
  scanIntervalSeconds: number
  minLiquidity: number
  maxMarketAgeHours: number
  minOdds: number
  maxOdds: number
}
