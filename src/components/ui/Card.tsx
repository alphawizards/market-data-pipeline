import React from 'react'
import { cn } from '@/utils/cn'

interface MatrixCardProps {
  children: React.ReactNode
  className?: string
  glow?: boolean
  title?: string
}

export function MatrixCard({ children, className, glow = false, title }: MatrixCardProps) {
  return (
    <div
      className={cn(
        'bg-matrix-bg-secondary border border-matrix-border-primary p-4',
        glow && 'matrix-glow',
        className,
      )}
    >
      {title && (
        <div className="border-b border-matrix-border-primary pb-2 mb-4">
          <span className="text-matrix-primary text-xs uppercase tracking-wider font-mono">
            {title}
          </span>
        </div>
      )}
      {children}
    </div>
  )
}
