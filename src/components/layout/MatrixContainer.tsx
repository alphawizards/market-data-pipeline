import { useMemo, type ReactNode } from 'react'
import { cn } from '@/utils/cn'

interface MatrixContainerProps {
  children: ReactNode
  className?: string
}

const MATRIX_CHARS = ['0','1','ﾊ','ﾐ','ﾋ','ｹ','ﾒ','ｴ','ｶ','ﾃ','ﾏ','ｷ','ﾑ','ﾕ','ﾗ','ｾ','ﾈ','ｽ','ﾀ','ﾆ','ｦ','ｷ']
const COLUMN_COUNT = 20

function randomChar() {
  return MATRIX_CHARS[Math.floor(Math.random() * MATRIX_CHARS.length)]
}

interface ColumnConfig {
  left: number
  delay: number
  char: string
}

export function MatrixContainer({ children, className }: MatrixContainerProps) {
  const columns = useMemo<ColumnConfig[]>(() => {
    return Array.from({ length: COLUMN_COUNT }, (_, i) => ({
      left: Math.round((i / COLUMN_COUNT) * 100),
      delay: parseFloat((Math.random() * 5).toFixed(2)),
      char: randomChar(),
    }))
  }, [])

  return (
    <div className={cn('relative min-h-screen bg-matrix-bg', className)}>
      {/* Background rain columns */}
      <div className="fixed inset-0 z-0 overflow-hidden pointer-events-none" aria-hidden="true">
        {columns.map((col, i) => (
          <span
            key={i}
            className="absolute top-0 text-matrix-secondary font-mono text-sm opacity-20 animate-matrix-rain select-none"
            style={{
              left: `${col.left}%`,
              animationDelay: `${col.delay}s`,
            }}
          >
            {col.char}
          </span>
        ))}
      </div>

      {/* Foreground content */}
      <div className="relative z-10">
        {children}
      </div>
    </div>
  )
}
