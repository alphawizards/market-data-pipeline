import { create } from 'zustand'
import { devtools, persist } from 'zustand/middleware'
import type { Signer, JsonRpcProvider } from 'ethers'
import type { ApprovalState } from '@/types/wallet'

interface WalletStoreState {
  address: string | null
  balance: number
  isConnected: boolean
  chainId: number
  approvals: ApprovalState
  // Runtime-only: non-serialisable ethers.js objects — excluded from persist
  signer: Signer | null
  provider: JsonRpcProvider | null
}

interface WalletStoreActions {
  setWalletState: (state: Partial<WalletStoreState>) => void
  setBalance: (balance: number) => void
  setApprovals: (approvals: Partial<ApprovalState>) => void
  disconnect: () => void
}

const initialState: WalletStoreState = {
  address: null,
  balance: 0,
  isConnected: false,
  chainId: 0,
  approvals: { usdc: false, ctf: false },
  signer: null,
  provider: null,
}

export const useWalletStore = create<WalletStoreState & WalletStoreActions>()(
  persist(
    devtools(
      (set) => ({
        ...initialState,

        setWalletState: (partial) => set((state) => ({ ...state, ...partial })),

        setBalance: (balance) => set({ balance }),

        setApprovals: (approvals) =>
          set((state) => ({
            approvals: { ...state.approvals, ...approvals },
          })),

        disconnect: () => set({ ...initialState }),
      }),
      { name: 'WalletStore' },
    ),
    {
      name: 'polymarket-wallet',
      partialize: (state) => ({
        address: state.address,
        isConnected: state.isConnected,
        chainId: state.chainId,
        approvals: state.approvals,
      }),
    },
  ),
)
