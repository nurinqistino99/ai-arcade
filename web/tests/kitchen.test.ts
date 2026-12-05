import { describe, expect, it } from 'vitest'
import { attemptText, foodPicture, lastLineFor, reactionFor, stationOf } from '../app/utils/kitchen'

// The four stations light up from the job's own progress lines (kitchen/flow.py). The page decides nothing.
describe('stationOf: which station is working', () => {
  it.each([
    ['Inspector: 4 usable, 1 set aside.', 'pantry'],
    ['Chef: cooking attempt 2 of 3.', 'stove'],
    ['Allergy check: passed.', 'counter'],
    ['Critic: 8/10.', 'judge'],
    ['Served!', null],
  ])('%s -> %s', (line, station) => expect(stationOf(line)).toBe(station))
  it('nothing is lit before the first line', () => expect(stationOf(undefined)).toBe(null))
})

describe('attemptText: the try counter comes from the server', () => {
  it('reads the latest chef line', () => {
    expect(attemptText(['Inspector: 3 usable, 0 set aside.', 'Chef: cooking attempt 1 of 3.', 'Critic: 5/10.', 'Chef: cooking attempt 2 of 3.'])).toBe('2/3')
  })
  it('is empty before the chef starts', () => expect(attemptText(['Inspector: 3 usable, 0 set aside.'])).toBe(''))
})

describe('lastLineFor: each agent card shows only what that agent reported', () => {
  const progress = ['Inspector: 3 usable, 0 set aside.', 'Chef: cooking attempt 1 of 3.', 'Critic: 5/10.', 'Chef: cooking attempt 2 of 3.']
  it('gives the latest line of that station, without its name', () => {
    expect(lastLineFor(progress, 'stove')).toBe('cooking attempt 2 of 3.')
    expect(lastLineFor(progress, 'judge')).toBe('5/10.')
  })
  it('is empty for an agent that has not reported yet', () => {
    expect(lastLineFor(progress, 'counter')).toBe('')
  })
})

// The fridge shows a picture for each food; an item it does not know gets a plain jar.
describe('foodPicture', () => {
  it.each([['eggs', '🥚'], ['Eggs', '🥚'], ['2 tomatoes', '🍅'], ['brown rice', '🍚'], ['chicken breast', '🍗'], ['tofu', 'tofu']])(
    '%s shows %s', (item, picture) => { expect(foodPicture(item)).toBe(picture) })
  it('gives a jar for food it does not know', () => {
    expect(foodPicture('dragon fruit jam')).toBe('🫙')
  })
})

// The crowd's reaction to the critic's score (the score itself comes from the server).
describe('reactionFor', () => {
  it.each([[0, 'boo'], [5, 'boo'], [6, 'hmm'], [7, 'hmm'], [8, 'yeay'], [10, 'yeay']] as const)('%i/10 gets %s', (score, sound) => {
    expect(reactionFor(score)).toBe(sound)
  })
})
