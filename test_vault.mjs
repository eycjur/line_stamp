import test from 'node:test'
import assert from 'node:assert/strict'
import {seal, unlock} from './vault.mjs'

test('暗号化保存と復号、誤ったパスフレーズと改変の拒否', async () => {
  const secret = 'test-only-secret'
  const pass = 'テスト用のパスフレーズ'
  const record = await seal(secret, pass)
  assert.ok(!record.includes(secret) && !record.includes(pass))
  assert.notEqual(record, await seal(secret, pass))
  assert.equal(await unlock(record, pass), secret)
  await assert.rejects(unlock(record, 'wrong'))
  const changed = JSON.parse(record)
  changed.ciphertext[0] ^= 1
  await assert.rejects(unlock(JSON.stringify(changed), pass))
})
