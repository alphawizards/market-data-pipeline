import { useEffect, useRef, type ReactNode } from 'react'
import { cn } from '@/utils/cn'

interface MatrixModalProps {
  isOpen: boolean
  onClose: () => void
  title?: string
  children: ReactNode
}

export function MatrixModal({ isOpen, onClose, title, children }: MatrixModalProps) {
  const onCloseRef = useRef(onClose)
  useEffect(() => { onCloseRef.current = onClose })

  useEffect(() => {
    if (!isOpen) return
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onCloseRef.current()
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [isOpen])

  if (!isOpen) return null

  return (
    <div
      className="fixed inset-0 bg-black/80 z-50 flex items-center justify-center"
      onClick={onClose}
    >
      <div
        className={cn(
          'bg-matrix-bg-secondary border border-matrix-border-primary matrix-glow',
          'w-full max-w-md p-4 relative',
        )}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Title bar */}
        <div className="flex items-center justify-between mb-4 pb-2 border-b border-matrix-border-primary">
          <span className="text-matrix-primary text-xs uppercase tracking-wider font-mono">
            {title ?? ''}
          </span>
          <button
            onClick={onClose}
            className="text-matrix-primary font-mono text-sm hover:text-black hover:bg-matrix-primary px-1 transition-colors duration-150"
            aria-label="Close"
          >
            [X]
          </button>
        </div>
        {children}
      </div>
    </div>
  )
}
