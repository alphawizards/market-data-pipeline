import { useState } from 'react'
import { MatrixCard } from '@/components/ui/Card'
import { MatrixButton } from '@/components/ui/Button'
import { MatrixInput } from '@/components/ui/Input'
import { useWallet } from '@/hooks/useWallet'
import type { WalletService } from '@/services/wallet/WalletService'

interface WalletConnectProps {
  walletService: WalletService
}

export function WalletConnect({ walletService }: WalletConnectProps) {
  const { address, balance, isConnected, approvals, connect, disconnect, approveUSDC, approveCTF } =
    useWallet(walletService)

  const [seedPhrase, setSeedPhrase] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleConnect() {
    setError(null)
    setLoading(true)
    try {
      await connect(seedPhrase.trim())
      setSeedPhrase('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'CONNECTION FAILED')
    } finally {
      setLoading(false)
    }
  }

  async function handleDisconnect() {
    setError(null)
    await disconnect()
  }

  async function handleApproveUSDC() {
    setError(null)
    setLoading(true)
    try {
      await approveUSDC()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'USDC APPROVAL FAILED')
    } finally {
      setLoading(false)
    }
  }

  async function handleApproveCTF() {
    setError(null)
    setLoading(true)
    try {
      await approveCTF()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'CTF APPROVAL FAILED')
    } finally {
      setLoading(false)
    }
  }

  return (
    <MatrixCard title="WALLET CONNECTION" className="max-w-md">
      {!isConnected ? (
        <div className="flex flex-col gap-4">
          <div>
            <label className="block text-xs uppercase tracking-wider text-matrix-muted font-mono mb-1">
              SEED PHRASE (12 / 24 WORDS)
            </label>
            <textarea
              value={seedPhrase}
              onChange={(e) => setSeedPhrase(e.target.value)}
              rows={3}
              className="w-full bg-matrix-bg text-matrix-primary border border-matrix-border-primary font-mono text-xs px-3 py-2 outline-none focus:ring-1 focus:ring-matrix-primary resize-none"
              placeholder="word1 word2 word3 ..."
              spellCheck={false}
            />
          </div>

          <p className="text-matrix-warning text-xs font-mono">
            [!] WARNING: NEVER share your seed phrase. This connects directly to your wallet.
          </p>

          <MatrixButton
            variant="primary"
            onClick={handleConnect}
            loading={loading}
            disabled={!seedPhrase.trim()}
          >
            CONNECT
          </MatrixButton>

          {error && (
            <p className="text-matrix-error text-xs font-mono">[ERROR] {error}</p>
          )}
        </div>
      ) : (
        <div className="flex flex-col gap-4">
          <div className="flex flex-col gap-1">
            <span className="text-matrix-muted text-xs font-mono uppercase tracking-wider">ADDRESS</span>
            <span className="text-matrix-primary text-xs font-mono break-all">{address}</span>
          </div>

          <div className="flex flex-col gap-1">
            <span className="text-matrix-muted text-xs font-mono uppercase tracking-wider">USDC BALANCE</span>
            <span className="text-matrix-primary text-sm font-mono">${balance.toFixed(2)}</span>
          </div>

          <div className="flex flex-col gap-2">
            <div className="flex items-center gap-2">
              <span className={approvals.usdc ? 'text-matrix-primary' : 'text-matrix-error'}>
                {approvals.usdc ? '✓' : '✗'}
              </span>
              <span className="text-xs font-mono text-matrix-muted uppercase">USDC APPROVED</span>
              {!approvals.usdc && (
                <MatrixButton variant="primary" size="sm" onClick={handleApproveUSDC} loading={loading}>
                  APPROVE USDC
                </MatrixButton>
              )}
            </div>
            <div className="flex items-center gap-2">
              <span className={approvals.ctf ? 'text-matrix-primary' : 'text-matrix-error'}>
                {approvals.ctf ? '✓' : '✗'}
              </span>
              <span className="text-xs font-mono text-matrix-muted uppercase">CTF APPROVED</span>
              {!approvals.ctf && (
                <MatrixButton variant="primary" size="sm" onClick={handleApproveCTF} loading={loading}>
                  APPROVE CTF
                </MatrixButton>
              )}
            </div>
          </div>

          <MatrixButton variant="danger" onClick={handleDisconnect}>
            DISCONNECT
          </MatrixButton>

          {error && (
            <p className="text-matrix-error text-xs font-mono">[ERROR] {error}</p>
          )}
        </div>
      )}
    </MatrixCard>
  )
}
