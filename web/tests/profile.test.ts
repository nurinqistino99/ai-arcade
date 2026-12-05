import { describe, expect, it } from 'vitest'
import { resultText, timeAgo } from '../app/utils/profile'

// The words for one finished game on the profile page (the numbers come from the server).
describe('resultText', () => {
  it.each([
    ['mystery', 'won', 1, 6, 'Case solved in 6 questions'],
    ['mystery', 'lost', 0, 12, 'The culprit got away'],
    ['kitchen', 'served', 9, 0, 'Served · 9/10 · no redos'],
    ['kitchen', 'served', 7, 1, 'Served · 7/10 · 1 redo'],
    ['kitchen', 'refused', 0, 2, 'Not served'],
    ['quiz', 'finished', 30, 1, '30 points'],
  ] as const)('%s %s', (game, outcome, points, effort, text) => {
    expect(resultText(game, outcome, points, effort)).toBe(text)
  })
  it('calls a won case or a served dish a win, and the rest not', () => {
    expect(resultText('mystery', 'won', 1, 3)).toContain('solved')
  })
})

describe('timeAgo', () => {
  const now = new Date('2026-12-05T12:00:00Z')
  it.each([
    ['2026-12-05T11:59:40Z', 'just now'],
    ['2026-12-05T11:55:00Z', '5 min ago'],
    ['2026-12-05T09:00:00Z', '3 h ago'],
    ['2026-12-04T11:00:00Z', 'yesterday'],
    ['2026-12-01T12:00:00Z', '4 days ago'],
  ])('%s is %s', (when, text) => {
    expect(timeAgo(when, now)).toBe(text)
  })
})
