import React from 'react'
import { cn } from '@/utils/cn'

interface MatrixButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'danger'
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean
  children: React.ReactNode
}

export function MatrixButton({
  variant = 'primary',
  size = 'md',
  loading = false,
  children,
  className,
  disabled,
  ...props
}: MatrixButtonProps) {
  const isDisabled = disabled || loading

  const variantClasses = {
    primary:
      'text-matrix-primary border-matrix-border-primary hover:bg-matrix-primary hover:text-black',
    secondary:
      'text-matrix-muted border-matrix-muted hover:bg-matrix-muted hover:text-matrix-primary',
    danger:
      'text-matrix-error border-matrix-border-error hover:bg-matrix-error hover:text-black',
  }

  const sizeClasses = {
    sm: 'text-xs px-2 py-1',
    md: 'text-sm px-4 py-2',
    lg: 'text-base px-6 py-3',
  }

  return (
    <button
      {...props}
      disabled={isDisabled}
      className={cn(
        'font-mono border transition-colors duration-150 uppercase tracking-wider',
        variantClasses[variant],
        sizeClasses[size],
        isDisabled && 'opacity-50 cursor-not-allowed',
        className,
      )}
    >
      {loading ? (
        <span className="animate-matrix-flicker">[LOADING...]</span>
      ) : (
        children
      )}
    </button>
  )
}
