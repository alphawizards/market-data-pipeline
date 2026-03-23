const ALGORITHM = 'AES-GCM'
const KEY_LENGTH = 256
const IV_LENGTH = 12
const SALT_LENGTH = 16

async function deriveKey(password: string, salt: Uint8Array<ArrayBuffer>): Promise<CryptoKey> {
  const keyMaterial = await crypto.subtle.importKey(
    'raw',
    new TextEncoder().encode(password),
    'PBKDF2',
    false,
    ['deriveKey'],
  )
  return crypto.subtle.deriveKey(
    { name: 'PBKDF2', salt, iterations: 100_000, hash: 'SHA-256' },
    keyMaterial,
    { name: ALGORITHM, length: KEY_LENGTH },
    false,
    ['encrypt', 'decrypt'],
  )
}

async function encrypt(data: string, password: string): Promise<string> {
  const salt = crypto.getRandomValues(new Uint8Array(SALT_LENGTH))
  const iv = crypto.getRandomValues(new Uint8Array(IV_LENGTH))
  const key = await deriveKey(password, salt)
  const encrypted = await crypto.subtle.encrypt(
    { name: ALGORITHM, iv },
    key,
    new TextEncoder().encode(data),
  )
  const combined = new Uint8Array(SALT_LENGTH + IV_LENGTH + encrypted.byteLength)
  combined.set(salt, 0)
  combined.set(iv, SALT_LENGTH)
  combined.set(new Uint8Array(encrypted), SALT_LENGTH + IV_LENGTH)
  return btoa(String.fromCharCode(...combined))
}

async function decrypt(ciphertext: string, password: string): Promise<string> {
  const combined = Uint8Array.from(atob(ciphertext), c => c.charCodeAt(0))
  const salt = new Uint8Array(combined.subarray(0, SALT_LENGTH))
  const iv = new Uint8Array(combined.subarray(SALT_LENGTH, SALT_LENGTH + IV_LENGTH))
  const encrypted = new Uint8Array(combined.subarray(SALT_LENGTH + IV_LENGTH))
  const key = await deriveKey(password, salt)
  const decrypted = await crypto.subtle.decrypt({ name: ALGORITHM, iv }, key, encrypted)
  return new TextDecoder().decode(decrypted)
}

class SecureStorage {
  async setItem(storageKey: string, value: string, password: string): Promise<void> {
    const encrypted = await encrypt(value, password)
    localStorage.setItem(storageKey, encrypted)
  }

  async getItem(storageKey: string, password: string): Promise<string | null> {
    const raw = localStorage.getItem(storageKey)
    if (raw === null) return null
    try {
      return await decrypt(raw, password)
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
