import type { ethers } from 'ethers'

export interface WalletConnection {
  address: string
  sessionId: string
  signer: ethers.Signer
  provider: ethers.JsonRpcProvider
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
  signer: ethers.Signer | null
  provider: ethers.JsonRpcProvider | null
}

// Polygon contract addresses
export const CONTRACT_ADDRESSES = {
  EXCHANGE: '0x4bFB41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E',
  CTF: '0x4D97DCd97eC945f40cF65F87097ACe5EA0476045',
  USDC: '0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174',
} as const

export const POLYGON_RPC = 'https://polygon-rpc.com'
export const POLYGON_CHAIN_ID = 137
