import { ethers } from 'ethers'
import { POLYGON_RPC, POLYGON_CHAIN_ID, CONTRACT_ADDRESSES } from '@/types/wallet'
import type { WalletConnection, ApprovalState } from '@/types/wallet'
import { TradingError, ErrorType } from '@/types/api'

const USDC_ABI = [
  'function balanceOf(address) view returns (uint256)',
  'function allowance(address,address) view returns (uint256)',
  'function approve(address,uint256) returns (bool)',
]

const CTF_ABI = [
  'function isApprovedForAll(address,address) view returns (bool)',
  'function setApprovalForAll(address,bool) returns ()',
]

const CTF_EXCHANGE_ABI = [
  'function mergePositions(address,bytes32,uint256[],uint256) returns ()',
]

export class WalletService {
  private connection: WalletConnection | null = null

  async connect(seedPhrase: string): Promise<WalletConnection> {
    if (!ethers.Mnemonic.isValidMnemonic(seedPhrase.trim())) {
      throw new TradingError('Invalid seed phrase', ErrorType.WALLET)
    }
    const provider = new ethers.JsonRpcProvider(POLYGON_RPC)
    const wallet = ethers.Wallet.fromPhrase(seedPhrase.trim()).connect(provider)

    const network = await provider.getNetwork()
    if (Number(network.chainId) !== POLYGON_CHAIN_ID) {
      throw new TradingError(`Wrong network: expected Polygon (${POLYGON_CHAIN_ID}), got ${network.chainId}`, ErrorType.WALLET)
    }

    const connection: WalletConnection = {
      address: wallet.address,
      sessionId: crypto.randomUUID(),
      signer: wallet,
      provider,
    }
    this.connection = connection
    return connection
  }

  async getUSDCBalance(address: string): Promise<number> {
    this.requireConnection()
    const usdc = new ethers.Contract(CONTRACT_ADDRESSES.USDC, USDC_ABI, this.connection!.provider)
    const raw: bigint = await usdc.balanceOf(address)
    return Number(ethers.formatUnits(raw, 6)) // USDC has 6 decimals
  }

  async checkApprovals(address: string): Promise<ApprovalState> {
    this.requireConnection()
    const { provider } = this.connection!

    const usdc = new ethers.Contract(CONTRACT_ADDRESSES.USDC, USDC_ABI, provider)
    const ctf = new ethers.Contract(CONTRACT_ADDRESSES.CTF, CTF_ABI, provider)

    const [allowance, ctfApproved]: [bigint, boolean] = await Promise.all([
      usdc.allowance(address, CONTRACT_ADDRESSES.EXCHANGE),
      ctf.isApprovedForAll(address, CONTRACT_ADDRESSES.EXCHANGE),
    ])

    return {
      usdc: allowance > 0n,
      ctf: ctfApproved,
    }
  }

  async approveUSDC(): Promise<void> {
    this.requireConnection()
    const usdc = new ethers.Contract(CONTRACT_ADDRESSES.USDC, USDC_ABI, this.connection!.signer)
    const tx = await usdc.approve(CONTRACT_ADDRESSES.EXCHANGE, ethers.MaxUint256)
    await tx.wait()
  }

  async approveCTF(): Promise<void> {
    this.requireConnection()
    const ctf = new ethers.Contract(CONTRACT_ADDRESSES.CTF, CTF_ABI, this.connection!.signer)
    const tx = await ctf.setApprovalForAll(CONTRACT_ADDRESSES.EXCHANGE, true)
    await tx.wait()
  }

  async mergePositions(conditionId: string, size: number): Promise<void> {
    this.requireConnection()
    // Auto-merge UP+DOWN positions to USDC after dip arb completes
    const exchange = new ethers.Contract(
      CONTRACT_ADDRESSES.EXCHANGE,
      CTF_EXCHANGE_ABI,
      this.connection!.signer,
    )
    // conditionId is bytes32, partition is [1, 2] for binary markets, size in USDC units
    const sizeInUnits = ethers.parseUnits(size.toString(), 6)
    const tx = await exchange.mergePositions(
      CONTRACT_ADDRESSES.USDC,
      conditionId,
      [1, 2],
      sizeInUnits,
    )
    await tx.wait()
  }

  disconnect(): void {
    this.connection = null
  }

  getConnection(): WalletConnection | null {
    return this.connection
  }

  private requireConnection(): void {
    if (!this.connection) {
      throw new TradingError('Wallet not connected', ErrorType.WALLET)
    }
  }
}
