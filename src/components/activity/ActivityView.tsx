import { useEffect, useRef, useState } from 'react'
import { cn } from '@/utils/cn'
import type { ActivityItem, LogLevel, LogCategory } from '@/types/api'

interface ActivityViewProps {
  logs: ActivityItem[]
}

const CATEGORY_FILTERS: Array<LogCategory | 'all'> = ['all', 'market', 'trade', 'llm', 'wallet', 'system']
const LEVEL_FILTERS: Array<LogLevel | 'all'> = ['all', 'info', 'warn', 'error']

function levelColor(level: LogLevel): string {
  switch (level) {
    case 'info':  return 'text-matrix-primary'
    case 'warn':  return 'text-matrix-warning'
    case 'error': return 'text-matrix-error'
  }
}

export function ActivityView({ logs }: ActivityViewProps) {
  const [categoryFilter, setCategoryFilter] = useState<LogCategory | 'all'>('all')
  const [levelFilter, setLevelFilter]       = useState<LogLevel | 'all'>('all')
  const listRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to top when new log entries arrive (newest-first),
  // but only if the user hasn't scrolled down into older entries.
  useEffect(() => {
    const el = listRef.current
    if (el && el.scrollTop === 0) {
      el.scrollTop = 0
    }
  }, [logs])

  const filtered = logs.filter((log) => {
    const catMatch   = categoryFilter === 'all' || log.category === categoryFilter
    const levelMatch = levelFilter === 'all'    || log.type === levelFilter
    return catMatch && levelMatch
  })

  return (
    <div className="flex flex-col h-full p-4 gap-3">
      {/* Filter row */}
      <div className="flex flex-wrap gap-4 shrink-0">
        {/* Category filter */}
        <div className="flex gap-1 flex-wrap">
          {CATEGORY_FILTERS.map((cat) => (
            <FilterButton
              key={cat}
              label={cat.toUpperCase()}
              active={categoryFilter === cat}
              onClick={() => setCategoryFilter(cat)}
            />
          ))}
        </div>

        {/* Level filter */}
        <div className="flex gap-1 flex-wrap">
          {LEVEL_FILTERS.map((lvl) => (
            <FilterButton
              key={lvl}
              label={lvl.toUpperCase()}
              active={levelFilter === lvl}
              onClick={() => setLevelFilter(lvl)}
              variant={lvl === 'error' ? 'danger' : lvl === 'warn' ? 'warn' : 'default'}
            />
          ))}
        </div>
      </div>

      {/* Log list */}
      <div
        ref={listRef}
        className="flex-1 overflow-y-auto border border-matrix-border-primary bg-matrix-bg-secondary p-2 flex flex-col gap-0.5"
      >
        {filtered.length === 0 ? (
          <span className="text-matrix-muted text-xs font-mono">[NO LOG ENTRIES]</span>
        ) : (
          filtered.map((log) => (
            <div key={log.id} className="flex gap-2 text-xs font-mono leading-relaxed">
              <span className="text-matrix-muted shrink-0">
                [{log.timestamp.toLocaleTimeString()}]
              </span>
              <span
                className={cn(
                  'uppercase shrink-0',
                  levelColor(log.type),
                )}
              >
                [{log.type.toUpperCase()}]
              </span>
              <span className="text-matrix-muted uppercase shrink-0">
                [{log.category.toUpperCase()}]
              </span>
              <span className={cn('break-all', levelColor(log.type))}>
                {log.message}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

interface FilterButtonProps {
  label: string
  active: boolean
  onClick: () => void
  variant?: 'default' | 'danger' | 'warn'
}

function FilterButton({ label, active, onClick, variant = 'default' }: FilterButtonProps) {
  const baseClass = 'font-mono text-xs px-2 py-0.5 border uppercase tracking-wider transition-colors duration-100 cursor-pointer'
  const activeClass = {
    default: 'text-black bg-matrix-primary border-matrix-primary',
    danger:  'text-black bg-matrix-error border-matrix-border-error',
    warn:    'text-black bg-matrix-warning border-matrix-warning',
  }
  const inactiveClass = {
    default: 'text-matrix-muted border-matrix-muted hover:text-matrix-primary hover:border-matrix-primary',
    danger:  'text-matrix-error border-matrix-border-error hover:bg-matrix-error hover:text-black',
    warn:    'text-matrix-warning border-matrix-warning hover:bg-matrix-warning hover:text-black',
  }

  return (
    <button
      onClick={onClick}
      className={cn(baseClass, active ? activeClass[variant] : inactiveClass[variant])}
    >
      {label}
    </button>
  )
}
