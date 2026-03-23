import type { Signer, JsonRpcProvider } from 'ethers'

export interface WalletConnection {
  address: string
  sessionId: string
  signer: Signer
  provider: JsonRpcProvider
}

export interface ApprovalState {
  usdc: boolean
  ctf: boolean
}

export interface WalletState {
  address: string | null
  balance: number
  isConnected: boolean
  chainId: number
  approvals: ApprovalState
  signer: Signer | null
  provider: JsonRpcProvider | null
}

// Contract addresses on Polygon mainnet.
// Override via VITE_POLYMARKET_* env vars for different networks.
export const CONTRACT_ADDRESSES = {
  EXCHANGE: import.meta.env.VITE_POLYMARKET_EXCHANGE_ADDRESS || '0x4bFB41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E',
  CTF: import.meta.env.VITE_POLYMARKET_CTF_ADDRESS || '0x4D97DCd97eC945f40cF65F87097ACe5EA0476045',
  USDC: import.meta.env.VITE_POLYMARKET_USDC_ADDRESS || '0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174',
} as const

export const POLYGON_RPC = 'https://polygon-rpc.com'
// Note: import.meta.env.VITE_POLYMARKET_CHAIN_ID is a string — always use Number() to coerce before comparing to this value
export const POLYGON_CHAIN_ID = 137
