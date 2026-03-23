import { cn } from '@/utils/cn'

interface LoadingProps {
  text?: string
  size?: 'sm' | 'md' | 'lg'
}

export function Loading({ text = 'LOADING...', size = 'md' }: LoadingProps) {
  const sizeClasses = {
    sm: 'text-xs',
    md: 'text-sm',
    lg: 'text-base',
  }

  return (
    <div className="flex items-center gap-2">
      <span
        className={cn(
          'text-matrix-primary font-mono uppercase animate-matrix-flicker',
          sizeClasses[size],
        )}
      >
        {text}
      </span>
    </div>
  )
}
