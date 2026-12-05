import { describe, expect, it } from 'vitest'
import { AVATAR_PARTS, DEFAULT_AVATAR, cleanAvatar, randomAvatar } from '../app/utils/avatar'
import { DEFAULT_PREFS, cleanPrefs } from '../app/utils/prefs'

// The avatar and the settings are saved in this browser only (docs/FRONTEND_DECISIONS.md). Anything read back
// from localStorage could have been changed by hand, so it is checked before use.

describe('cleanAvatar: only known parts are kept', () => {
  it('keeps a valid avatar as it is', () => {
    const avatar = { body: 'teal', hair: 'spiky', outfit: 'hoodie', accessory: 'glasses', expression: 'grin' }
    expect(cleanAvatar(avatar)).toEqual(avatar)
  })
  it('replaces unknown or missing parts with the default', () => {
    expect(cleanAvatar({ body: '<script>', hair: 'spiky' })).toEqual({ ...DEFAULT_AVATAR, hair: 'spiky' })
  })
  it.each([null, 'text', 42, [], undefined])('gives the default for %s', (raw) => {
    expect(cleanAvatar(raw)).toEqual(DEFAULT_AVATAR)
  })
  it('drops extra fields', () => {
    expect(Object.keys(cleanAvatar({ ...DEFAULT_AVATAR, token: 'x' }))).toEqual(Object.keys(DEFAULT_AVATAR))
  })
  it('randomAvatar only picks known parts', () => {
    const avatar = randomAvatar(() => 0.999)
    for (const [part, options] of Object.entries(AVATAR_PARTS)) {
      expect(options.map(o => o.id)).toContain(avatar[part as keyof typeof avatar])
    }
  })
})

describe('cleanPrefs: settings remembered on this device', () => {
  it('sound and music are off until the player turns them on', () => {
    expect(DEFAULT_PREFS.sound).toBe(false)
    expect(DEFAULT_PREFS.music).toBe(false)
    expect(DEFAULT_PREFS.motion).toBe(true)
  })
  it('keeps valid settings and keeps the volume between 0 and 1', () => {
    expect(cleanPrefs({ motion: false, sound: true, music: true, volume: 0.5 })).toEqual({ motion: false, sound: true, music: true, volume: 0.5 })
    expect(cleanPrefs({ volume: 7 }).volume).toBe(1)
    expect(cleanPrefs({ volume: -1 }).volume).toBe(0)
  })
  it('ignores values of the wrong type', () => {
    expect(cleanPrefs({ motion: 'no', volume: 'loud' })).toEqual(DEFAULT_PREFS)
    expect(cleanPrefs('garbage')).toEqual(DEFAULT_PREFS)
  })
})
