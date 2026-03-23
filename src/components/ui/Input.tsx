import React from 'react'
import { cn } from '@/utils/cn'

interface MatrixInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string
  error?: string
}

export function MatrixInput({ label, error, className, id, ...props }: MatrixInputProps) {
  const inputId = id ?? label?.toLowerCase().replace(/\s+/g, '-')

  return (
    <div className="w-full">
      {label && (
        <label
          htmlFor={inputId}
          className="block text-xs uppercase tracking-wider text-matrix-muted font-mono mb-1"
        >
          {label}
        </label>
      )}
      <input
        {...props}
        id={inputId}
        className={cn(
          'w-full bg-matrix-bg text-matrix-primary border font-mono px-3 py-2',
          'outline-none focus:ring-1 focus:ring-matrix-primary',
          error
            ? 'border-matrix-border-error'
            : 'border-matrix-border-primary',
          className,
        )}
      />
      {error && (
        <p className="mt-1 text-xs text-matrix-error font-mono">{error}</p>
      )}
    </div>
  )
}
