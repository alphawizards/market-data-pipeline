import axios, { type AxiosInstance, type AxiosRequestConfig } from 'axios'
import { TradingError, ErrorType } from '@/types/api'

interface CacheEntry<T> {
  data: T
  expiresAt: number
}

class TTLCache<T> {
  private cache = new Map<string, CacheEntry<T>>()

  get(key: string): T | null {
    const entry = this.cache.get(key)
    if (!entry || Date.now() > entry.expiresAt) {
      this.cache.delete(key)
      return null
    }
    return entry.data
  }

  set(key: string, data: T, ttlMs: number): void {
    this.cache.set(key, { data, expiresAt: Date.now() + ttlMs })
  }

  clear(): void {
    this.cache.clear()
  }
}

class RateLimiter {
  private requests = new Map<string, number[]>()

  async throttle(endpoint: string, maxRequests: number, windowMs: number): Promise<void> {
    const now = Date.now()
    const windowStart = now - windowMs
    const recent = (this.requests.get(endpoint) ?? []).filter(t => t > windowStart)

    if (recent.length >= maxRequests) {
      const waitTime = recent[0]! + windowMs - now
      await new Promise<void>(resolve => setTimeout(resolve, waitTime))
    }

    recent.push(Date.now())
    this.requests.set(endpoint, recent)
  }
}

class CircuitBreaker {
  private failureCount = 0
  private lastFailureTime = 0
  private isOpen = false
  private readonly threshold: number
  private readonly recoveryMs: number

  constructor(threshold = 5, recoveryMs = 60_000) {
    this.threshold = threshold
    this.recoveryMs = recoveryMs
  }

  async execute<T>(operation: () => Promise<T>): Promise<T> {
    if (this.isOpen) {
      if (Date.now() - this.lastFailureTime > this.recoveryMs) {
        this.isOpen = false
        this.failureCount = 0
      } else {
        throw new TradingError('Circuit breaker open — too many failures', ErrorType.NETWORK)
      }
    }

    try {
      const result = await operation()
      this.failureCount = 0
      return result
    } catch (error) {
      this.failureCount++
      this.lastFailureTime = Date.now()
      if (this.failureCount >= this.threshold) {
        this.isOpen = true
      }
      throw error
    }
  }
}

// Singleton instances — shared across all API client instances
const globalRateLimiter = new RateLimiter()
const globalCircuitBreaker = new CircuitBreaker()

const RETRYABLE_STATUS_CODES = [429, 500, 502, 503, 504]

async function withRetry<T>(
  operation: () => Promise<T>,
  maxRetries = 3,
  initialDelayMs = 1000,
): Promise<T> {
  let lastError: unknown
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      return await operation()
    } catch (error: unknown) {
      lastError = error
      const response = (error as { response?: { status?: number } })?.response
      const statusCode = response?.status
      const isRetryable = statusCode !== undefined && RETRYABLE_STATUS_CODES.includes(statusCode)
      if (!isRetryable || attempt === maxRetries) {
        // Wrap in TradingError for consistent error handling
        if (error instanceof TradingError) throw error
        const errorType = statusCode === 429 ? ErrorType.API_RATE_LIMIT
          : statusCode !== undefined ? ErrorType.API_ERROR
          : ErrorType.NETWORK
        throw new TradingError(
          `API call failed: ${statusCode ?? 'network error'}`,
          errorType,
          statusCode,
        )
      }
      await new Promise<void>(resolve =>
        setTimeout(resolve, initialDelayMs * Math.pow(2, attempt - 1))
      )
    }
  }
  throw lastError
}

export abstract class BaseApiClient {
  protected readonly axios: AxiosInstance
  protected readonly rateLimiter = globalRateLimiter
  protected readonly circuitBreaker = globalCircuitBreaker
  protected readonly cache = new TTLCache<unknown>()

  constructor(baseURL: string, timeoutMs = 10_000) {
    this.axios = axios.create({ baseURL, timeout: timeoutMs })
  }

  protected async get<T>(
    path: string,
    params?: Record<string, unknown>,
    cacheTtlMs?: number,
  ): Promise<T> {
    const cacheKey = path + JSON.stringify(params ?? {})
    if (cacheTtlMs !== undefined) {
      const cached = this.cache.get(cacheKey)
      if (cached !== null) return cached as T
    }

    await this.rateLimiter.throttle('api', 60, 60_000)
    const result = await this.circuitBreaker.execute(() =>
      withRetry(() =>
        this.axios.get<T>(path, { params } as AxiosRequestConfig).then(r => r.data)
      )
    )

    if (cacheTtlMs !== undefined) {
      this.cache.set(cacheKey, result, cacheTtlMs)
    }
    return result
  }

  protected async post<T>(path: string, data?: unknown): Promise<T> {
    await this.rateLimiter.throttle('api', 60, 60_000)
    return this.circuitBreaker.execute(() =>
      withRetry(() =>
        this.axios.post<T>(path, data).then(r => r.data)
      )
    )
  }
}
