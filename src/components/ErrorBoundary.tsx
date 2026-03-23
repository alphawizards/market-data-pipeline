import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
  error: Error | null
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, error: null }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('[POLYMARKET BOT ERROR]', error, info.componentStack)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-matrix-bg flex items-center justify-center font-mono">
          <div className="border border-matrix-error p-8 max-w-lg text-center">
            <div className="text-matrix-error text-xl mb-4">
              [SYSTEM ERROR]
            </div>
            <div className="text-matrix-muted text-sm mb-6">
              {this.state.error?.message ?? 'An unexpected error occurred'}
            </div>
            <button
              className="text-matrix-primary border border-matrix-primary px-4 py-2 hover:bg-matrix-primary hover:text-matrix-bg transition-colors uppercase tracking-wider text-sm font-mono"
              onClick={() => this.setState({ hasError: false, error: null })}
            >
              [RESTART]
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
