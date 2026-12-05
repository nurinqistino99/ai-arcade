import { describe, expect, it } from 'vitest'
import { PORTAL_SPOTS, START, nearestPortal, step } from '../app/utils/plaza'

// The Arcadia plaza: the avatar walks left and right; standing near a portal lights it up.
describe('walking on the plaza', () => {
  it('starts in the middle of the plaza', () => {
    expect(START).toBe(50)
  })
  it('moves a step each key press and never leaves the plaza', () => {
    expect(step(50, 1)).toBeGreaterThan(50)
    expect(step(50, -1)).toBeLessThan(50)
    expect(step(0, -1)).toBe(0)
    expect(step(100, 1)).toBe(100)
  })
})

describe('nearestPortal: which portal lights up', () => {
  it.each(PORTAL_SPOTS.map(spot => [spot.game, spot.x] as const))('standing at the %s portal lights it', (game, x) => {
    expect(nearestPortal(x)).toBe(game)
  })
  it('nothing lights up between portals', () => {
    expect(nearestPortal(33)).toBe(null)
  })
  it('the three games each have one portal', () => {
    expect(PORTAL_SPOTS.map(spot => spot.game)).toEqual(['mystery', 'kitchen', 'quiz'])
  })
})
