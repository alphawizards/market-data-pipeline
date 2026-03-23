const ALGORITHM = 'AES-GCM'
const KEY_LENGTH = 256
const IV_LENGTH = 12

async function deriveKey(password: string): Promise<CryptoKey> {
  const encoder = new TextEncoder()
  const keyMaterial = await crypto.subtle.importKey(
    'raw',
    encoder.encode(password),
    'PBKDF2',
    false,
    ['deriveKey'],
  )
  const salt = encoder.encode('polymarket-bot-salt-v1')
  return crypto.subtle.deriveKey(
    { name: 'PBKDF2', salt, iterations: 100_000, hash: 'SHA-256' },
    keyMaterial,
    { name: ALGORITHM, length: KEY_LENGTH },
    false,
    ['encrypt', 'decrypt'],
  )
}

async function encrypt(data: string, key: CryptoKey): Promise<string> {
  const iv = crypto.getRandomValues(new Uint8Array(IV_LENGTH))
  const encrypted = await crypto.subtle.encrypt(
    { name: ALGORITHM, iv },
    key,
    new TextEncoder().encode(data),
  )
  const combined = new Uint8Array(iv.length + encrypted.byteLength)
  combined.set(iv)
  combined.set(new Uint8Array(encrypted), iv.length)
  return btoa(String.fromCharCode(...combined))
}

async function decrypt(ciphertext: string, key: CryptoKey): Promise<string> {
  const combined = Uint8Array.from(atob(ciphertext), c => c.charCodeAt(0))
  const iv = combined.slice(0, IV_LENGTH)
  const encrypted = combined.slice(IV_LENGTH)
  const decrypted = await crypto.subtle.decrypt({ name: ALGORITHM, iv }, key, encrypted)
  return new TextDecoder().decode(decrypted)
}

class SecureStorage {
  private keyCache = new Map<string, CryptoKey>()

  private async getKey(password: string): Promise<CryptoKey> {
    if (!this.keyCache.has(password)) {
      this.keyCache.set(password, await deriveKey(password))
    }
    return this.keyCache.get(password)!
  }

  async setItem(storageKey: string, value: string, password: string): Promise<void> {
    const key = await this.getKey(password)
    const encrypted = await encrypt(value, key)
    localStorage.setItem(storageKey, encrypted)
  }

  async getItem(storageKey: string, password: string): Promise<string | null> {
    const raw = localStorage.getItem(storageKey)
    if (raw === null) return null
    try {
      const key = await this.getKey(password)
      return await decrypt(raw, key)
    } catch {
      return null
    }
  }

  removeItem(storageKey: string): void {
    localStorage.removeItem(storageKey)
  }

  clear(): void {
    localStorage.clear()
  }
}

export const secureStorage = new SecureStorage()
