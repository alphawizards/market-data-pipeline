import { useCallback } from 'react'
import { useShallow } from 'zustand/react/shallow'
import { useWalletStore } from '@/stores/walletStore'
import type { WalletService } from '@/services/wallet/WalletService'

export function useWallet(walletService: WalletService) {
  const {
    address, balance, isConnected, chainId, approvals, signer,
    setWalletState, setBalance, setApprovals, disconnect: storeDisconnect,
  } = useWalletStore(
    useShallow((s) => ({
      address: s.address,
      balance: s.balance,
      isConnected: s.isConnected,
      chainId: s.chainId,
      approvals: s.approvals,
      signer: s.signer,
      setWalletState: s.setWalletState,
      setBalance: s.setBalance,
      setApprovals: s.setApprovals,
      disconnect: s.disconnect,
    }))
  )

  const connect = useCallback(async (seedPhrase: string) => {
    const connection = await walletService.connect(seedPhrase)
    const balance = await walletService.getUSDCBalance(connection.address)
    const approvals = await walletService.checkApprovals(connection.address)
    setWalletState({
      address: connection.address,
      balance,
      isConnected: true,
      chainId: 137,
      approvals,
      signer: connection.signer,
      provider: connection.provider,
    })
  }, [walletService, setWalletState])

  const disconnect = useCallback(async () => {
    await walletService.disconnect()
    storeDisconnect()
  }, [walletService, storeDisconnect])

  const checkApprovals = useCallback(async () => {
    if (!address) return
    const approvals = await walletService.checkApprovals(address)
    setApprovals(approvals)
  }, [walletService, address, setApprovals])

  const approveUSDC = useCallback(async () => {
    if (!signer) throw new Error('No signer available')
    await walletService.approveUSDC()
    setApprovals({ usdc: true })
  }, [walletService, signer, setApprovals])

  const approveCTF = useCallback(async () => {
    if (!signer) throw new Error('No signer available')
    await walletService.approveCTF()
    setApprovals({ ctf: true })
  }, [walletService, signer, setApprovals])

  return {
    address, balance, isConnected, chainId, approvals, signer,
    connect,
    disconnect,
    checkApprovals,
    approveUSDC,
    approveCTF,
  }
}
