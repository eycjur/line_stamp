const encoder = new TextEncoder()

async function derive(passphrase, salt) {
  const material = typeof passphrase === 'string' ? await crypto.subtle.importKey(
    'raw', encoder.encode(passphrase), 'PBKDF2', false, ['deriveKey']
  ) : passphrase
  return crypto.subtle.deriveKey(
    {name: 'PBKDF2', salt, iterations: 600000, hash: 'SHA-256'},
    material, {name: 'AES-GCM', length: 256}, false, ['encrypt', 'decrypt']
  )
}

export async function seal(secret, passphrase) {
  const salt = crypto.getRandomValues(new Uint8Array(16))
  const iv = crypto.getRandomValues(new Uint8Array(12))
  const key = await derive(passphrase, salt)
  const ciphertext = await crypto.subtle.encrypt({name:'AES-GCM', iv}, key, encoder.encode(secret))
  return JSON.stringify({salt:[...salt], iv:[...iv], ciphertext:[...new Uint8Array(ciphertext)]})
}

export async function unlock(record, passphrase) {
  const {salt, iv, ciphertext} = JSON.parse(record)
  const key = await derive(passphrase, new Uint8Array(salt))
  const plaintext = await crypto.subtle.decrypt(
    {name:'AES-GCM', iv:new Uint8Array(iv)}, key, new Uint8Array(ciphertext)
  )
  return new TextDecoder().decode(plaintext)
}

export async function browserKey(action) {
  const generated = action === 'create' && await crypto.subtle.importKey(
    'raw', crypto.getRandomValues(new Uint8Array(32)), 'PBKDF2', false, ['deriveKey']
  )
  return new Promise((resolve, reject) => {
    const open = indexedDB.open('stamp-vault', 1)
    open.onupgradeneeded = () => open.result.createObjectStore('keys')
    open.onerror = () => reject(open.error)
    open.onsuccess = () => {
      const db = open.result
      const tx = db.transaction('keys', 'readwrite')
      const store = tx.objectStore('keys')
      const read = store.get('gateway')
      read.onsuccess = () => {
        if (action === 'delete') store.delete('gateway')
        else if (generated && !read.result) store.add(generated, 'gateway')
      }
      tx.oncomplete = () => resolve(read.result || generated)
      tx.onabort = () => reject(tx.error)
      db.close()
    }
  })
}
