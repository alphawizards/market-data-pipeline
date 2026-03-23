/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_OPENROUTER_API_KEY: string
  readonly VITE_POLYMARKET_CHAIN_ID: string
  readonly VITE_POLYMARKET_EXCHANGE_ADDRESS: string
  readonly VITE_POLYMARKET_CTF_ADDRESS: string
  readonly VITE_POLYMARKET_USDC_ADDRESS: string
  readonly VITE_APP_VERSION: string
  readonly VITE_ENVIRONMENT: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
