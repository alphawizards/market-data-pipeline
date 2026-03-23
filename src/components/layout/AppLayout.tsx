import type { ReactNode } from 'react'
import { MatrixContainer } from './MatrixContainer'
import { Sidebar, type ViewName } from './Sidebar'
import { Header } from './Header'

interface AppLayoutProps {
  children: ReactNode
  activeView: ViewName
  onViewChange: (view: ViewName) => void
  address: string | null
  balance: number
  isConnected: boolean
  llmEnabled: boolean
  arbEnabled: boolean
}

export function AppLayout({
  children,
  activeView,
  onViewChange,
  address,
  balance,
  isConnected,
  llmEnabled,
  arbEnabled,
}: AppLayoutProps) {
  return (
    <div className="flex h-screen overflow-hidden bg-matrix-bg">
      {/* Background rain — fixed, z-0 */}
      <MatrixContainer className="fixed inset-0 z-0 pointer-events-none">
        {/* rain only, no children */}
        <></>
      </MatrixContainer>

      {/* Sidebar — z-20 */}
      <Sidebar activeView={activeView} onViewChange={onViewChange} />

      {/* Main area — offset for sidebar width (w-16 = 4rem) */}
      <div className="relative z-10 flex flex-col flex-1 ml-16 overflow-hidden">
        <Header
          address={address}
          balance={balance}
          isConnected={isConnected}
          llmEnabled={llmEnabled}
          arbEnabled={arbEnabled}
        />
        {/* Scrollable content */}
        <main className="flex-1 overflow-y-auto">
          {children}
        </main>
      </div>
    </div>
  )
}
