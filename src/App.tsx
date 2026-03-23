import { createContext, useContext, useEffect, useState } from 'react'
import { ErrorBoundary } from '@/components/ErrorBoundary'
import { AppLayout } from '@/components/layout/AppLayout'
import { WalletConnect } from '@/components/WalletConnect'
import { TradingTerminal } from '@/components/terminal/TradingTerminal'
import { MarketsView } from '@/components/dashboard/MarketsView'
import { PortfolioView } from '@/components/portfolio/PortfolioView'
import { ActivityView } from '@/components/activity/ActivityView'
import { SettingsView } from '@/components/settings/SettingsView'
import { ActivityLogger } from '@/services/trading/ActivityLogger'
import { GammaClient } from '@/services/api/GammaClient'
import { CLOBClient } from '@/services/api/CLOBClient'
import { DataClient } from '@/services/api/DataClient'
import { OpenRouterService } from '@/services/llm/OpenRouterService'
import { RealtimeService } from '@/services/realtime/RealtimeService'
import { WalletService } from '@/services/wallet/WalletService'
import { MarketScanner } from '@/services/trading/MarketScanner'
import { PositionManager } from '@/services/trading/PositionManager'
import { TradingService } from '@/services/trading/TradingService'
import { AutoTradingEngine } from '@/services/trading/AutoTradingEngine'
import { DipDetector } from '@/services/strategies/DipDetector'
import { LLMPredictionStrategy } from '@/services/strategies/LLMPredictionStrategy'
import { DipArbStrategy } from '@/services/strategies/DipArbStrategy'
import { StrategyManager } from '@/services/strategies/StrategyManager'
import { useWallet } from '@/hooks/useWallet'
import type { ActivityItem, Market, Position, StrategyStats } from '@/types/api'
import type { ViewName } from '@/components/layout/Sidebar'

// ── Module-level service singletons ─────────────────────────────────────────

const activityLogger = new ActivityLogger()
const gammaClient = new GammaClient()
const clobClient = new CLOBClient()
const dataClient = new DataClient()
const llmService = new OpenRouterService((import.meta.env.VITE_OPENROUTER_API_KEY as string | undefined) ?? '')
const realtimeService = new RealtimeService()
const walletService = new WalletService()
const tradingService = new TradingService(clobClient, walletService, activityLogger)
const marketScanner = new MarketScanner(gammaClient, activityLogger)
const positionManager = new PositionManager(
  dataClient,
  tradingService,
  activityLogger,
  () => walletService.getConnection()?.address ?? null,
)
const autoTradingEngine = new AutoTradingEngine(
  marketScanner,
  llmService,
  tradingService,
  positionManager,
  activityLogger,
)
const dipDetector = new DipDetector()
const llmStrategy = new LLMPredictionStrategy(autoTradingEngine, activityLogger)
const dipArbStrategy = new DipArbStrategy(
  tradingService,
  realtimeService,
  dipDetector,
  walletService,
  activityLogger,
)
const strategyManager = new StrategyManager(activityLogger)

// ── ServiceContext ────────────────────────────────────────────────────────────

interface Services {
  activityLogger: ActivityLogger
  walletService: WalletService
  realtimeService: RealtimeService
  strategyManager: StrategyManager
  llmStrategy: LLMPredictionStrategy
  dipArbStrategy: DipArbStrategy
  positionManager: PositionManager
}

export const ServiceContext = createContext<Services | null>(null)

export function useServices(): Services {
  const ctx = useContext(ServiceContext)
  if (!ctx) throw new Error('useServices must be used within App')
  return ctx
}

// ── App component ─────────────────────────────────────────────────────────────

export function App() {
  const [activeView, setActiveView] = useState<ViewName>('terminal')
  const [markets, _setMarkets] = useState<Market[]>([])
  const [positions, _setPositions] = useState<Position[]>([])
  const [selectedMarketId, setSelectedMarketId] = useState<string | null>(null)
  const [priceData, _setPriceData] = useState<number[]>([])
  const [activityLogs, setActivityLogs] = useState<ActivityItem[]>([])
  const [strategies, setStrategies] = useState<StrategyStats[]>([])
  const [llmEnabled, setLlmEnabled] = useState(false)
  const [arbEnabled, setArbEnabled] = useState(false)

  const wallet = useWallet(walletService)

  // Register strategies on mount
  useEffect(() => {
    strategyManager.registerStrategy(llmStrategy)
    strategyManager.registerStrategy(dipArbStrategy)
    return () => {
      strategyManager.unregisterStrategy(llmStrategy.name)
      strategyManager.unregisterStrategy(dipArbStrategy.name)
    }
  }, [])

  // Poll activity logs and strategy stats every 5 seconds
  useEffect(() => {
    const timer = setInterval(() => {
      const logs = activityLogger.getRecentLogs(200)
      setActivityLogs(logs)
      setStrategies(strategyManager.getStats())
    }, 5000)
    return () => clearInterval(timer)
  }, [])

  async function handleToggleStrategy(strategyName: string) {
    try {
      if (strategyName === llmStrategy.name) {
        if (llmEnabled) {
          await strategyManager.disableStrategy(llmStrategy.name)
          setLlmEnabled(false)
        } else {
          await strategyManager.enableStrategy(llmStrategy.name, wallet.balance)
          setLlmEnabled(true)
        }
      } else if (strategyName === dipArbStrategy.name) {
        if (arbEnabled) {
          await strategyManager.disableStrategy(dipArbStrategy.name)
          setArbEnabled(false)
        } else {
          await strategyManager.enableStrategy(dipArbStrategy.name, wallet.balance)
          setArbEnabled(true)
        }
      }
    } catch (err) {
      activityLogger.error('system', `Strategy toggle failed: ${String(err)}`)
    }
  }

  async function handleSellPosition(position: Position) {
    const tokenId = position.tokenId
    if (!tokenId) return
    const price = position.curPrice ?? position.avgPrice
    try {
      await tradingService.placeFOK(tokenId, 'SELL', price, position.size)
    } catch (err) {
      activityLogger.error('trade', `Sell failed: ${String(err)}`)
    }
  }

  return (
    <ErrorBoundary>
      <ServiceContext.Provider
        value={{
          activityLogger,
          walletService,
          realtimeService,
          strategyManager,
          llmStrategy,
          dipArbStrategy,
          positionManager,
        }}
      >
        <AppLayout
          activeView={activeView}
          onViewChange={setActiveView}
          address={wallet.address}
          balance={wallet.balance}
          isConnected={wallet.isConnected}
          llmEnabled={llmEnabled}
          arbEnabled={arbEnabled}
        >
          {activeView === 'terminal' && (
            <TradingTerminal
              markets={markets}
              selectedMarketId={selectedMarketId}
              onSelectMarket={(m) => setSelectedMarketId(m.id)}
              priceData={priceData}
              positions={positions}
              onSell={handleSellPosition}
              strategies={strategies}
              onToggleStrategy={handleToggleStrategy}
            />
          )}
          {activeView === 'markets' && (
            <MarketsView markets={markets} />
          )}
          {activeView === 'portfolio' && (
            <PortfolioView positions={positions} onSell={handleSellPosition} />
          )}
          {activeView === 'activity' && (
            <ActivityView logs={activityLogs} />
          )}
          {activeView === 'settings' && (
            <SettingsView
              openRouterKey={import.meta.env.VITE_OPENROUTER_API_KEY as string}
              onSaveApiKey={(_key) => activityLogger.info('system', 'API key updated')}
            />
          )}
          {!wallet.isConnected && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-matrix-bg/80">
              <WalletConnect walletService={walletService} />
            </div>
          )}
        </AppLayout>
      </ServiceContext.Provider>
    </ErrorBoundary>
  )
}
