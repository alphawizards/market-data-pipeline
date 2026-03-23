import type { LogEntry, LogLevel, LogCategory, ActivityItem } from '@/types/api'

const MAX_LOGS = 1000

export class ActivityLogger {
  private logs: LogEntry[] = []
  private readonly maxLogs: number
  private nextId = 0

  constructor(maxLogs = MAX_LOGS) {
    this.maxLogs = maxLogs
  }

  log(level: LogLevel, category: LogCategory, message: string, data?: unknown): void {
    const entry: LogEntry = { id: this.nextId++, timestamp: new Date(), level, category, message, data }
    this.logs.push(entry)
    if (this.logs.length > this.maxLogs) {
      this.logs.shift()
    }
  }

  info(category: LogCategory, message: string, data?: unknown): void {
    this.log('info', category, message, data)
  }

  warn(category: LogCategory, message: string, data?: unknown): void {
    this.log('warn', category, message, data)
  }

  error(category: LogCategory, message: string, data?: unknown): void {
    this.log('error', category, message, data)
  }

  getRecentLogs(limit = 50): ActivityItem[] {
    return this.logs
      .slice(-limit)
      .reverse()
      .map(entry => ({
        id: String(entry.id),
        type: entry.level,
        category: entry.category,
        message: entry.message,
        timestamp: entry.timestamp,
        data: entry.data,
      }))
  }

  getLogsByCategory(category: LogCategory, limit = 50): ActivityItem[] {
    return this.logs
      .filter(l => l.category === category)
      .slice(-limit)
      .reverse()
      .map(entry => ({
        id: String(entry.id),
        type: entry.level,
        category: entry.category,
        message: entry.message,
        timestamp: entry.timestamp,
        data: entry.data,
      }))
  }

  clear(): void {
    this.logs = []
  }

  getCount(): number {
    return this.logs.length
  }
}
