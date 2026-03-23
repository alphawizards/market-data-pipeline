import { useCallback } from 'react'
import { useWalletStore } from '@/stores/walletStore'
import type { WalletService } from '@/services/wallet/WalletService'

export function useWallet(walletService: WalletService) {
  const store = useWalletStore()

  const connect = useCallback(async (seedPhrase: string) => {
    const connection = await walletService.connect(seedPhrase)
    const balance = await walletService.getUSDCBalance(connection.address)
    const approvals = await walletService.checkApprovals(connection.address)
    store.setWalletState({
      address: connection.address,
      balance,
      isConnected: true,
      chainId: 137,
      approvals,
      signer: connection.signer,
      provider: connection.provider,
    })
  }, [walletService, store])

  const disconnect = useCallback(async () => {
    walletService.disconnect()
    store.disconnect()
  }, [walletService, store])

  const checkApprovals = useCallback(async () => {
    if (!store.address) return
    const approvals = await walletService.checkApprovals(store.address)
    store.setApprovals(approvals)
  }, [walletService, store])

  const approveUSDC = useCallback(async () => {
    if (!store.signer) throw new Error('No signer available')
    await walletService.approveUSDC()
    store.setApprovals({ usdc: true })
  }, [walletService, store])

  const approveCTF = useCallback(async () => {
    if (!store.signer) throw new Error('No signer available')
    await walletService.approveCTF()
    store.setApprovals({ ctf: true })
  }, [walletService, store])

  return {
    ...store,
    connect,
    disconnect,
    checkApprovals,
    approveUSDC,
    approveCTF,
  }
}
