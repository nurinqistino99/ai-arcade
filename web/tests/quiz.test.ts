import { existsSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { MUSIC_FILE } from '../app/utils/music'
import { moodFor, places, podium } from '../app/utils/quiz'

// The final podium only shows the server's scores in order; the winners themselves come from the server.
describe('places: who stands where', () => {
  it('puts the highest score first', () => {
    const rows = places({ me: 10, rookie: 40, professor: 20 })
    expect(rows.map(row => [row.id, row.place])).toEqual([['rookie', 1], ['professor', 2], ['me', 3]])
  })
  it('gives the same place to the same score, and the next score the next place', () => {
    const rows = places({ me: 0, rookie: 50, professor: 50, joker: 50 })
    expect(rows.map(row => row.place)).toEqual([1, 1, 1, 2])
    expect(rows.at(-1)!.id).toBe('me')
  })
  it('keeps the same order every time for a tie (by ID), so the podium does not jump about', () => {
    expect(places({ joker: 5, rookie: 5 }).map(row => row.id)).toEqual(['joker', 'rookie'])
  })
})

describe('podium: the three steps', () => {
  it('shows second place on the left, first in the middle, third on the right', () => {
    const steps = podium(places({ a: 30, b: 20, c: 10, d: 0 }))
    expect(steps.map(step => step.place)).toEqual([2, 1, 3])
    expect(steps.find(step => step.place === 1)!.rows.map(row => row.id)).toEqual(['a'])
  })
  it('puts everyone who tied on the same step', () => {
    const steps = podium(places({ me: 0, rookie: 50, professor: 50, joker: 50 }))
    expect(steps.find(step => step.place === 1)!.rows).toHaveLength(3)
    expect(steps.find(step => step.place === 2)!.rows.map(row => row.id)).toEqual(['me'])
  })
  it('leaves out a step nobody stands on', () => {
    expect(podium(places({ a: 5, b: 5 })).map(step => step.place)).toEqual([1])
  })
})

describe('moodFor: how a contestant reacts in the reveal', () => {
  it('cheers for the right answer and droops for a wrong one', () => {
    expect(moodFor(2, 2, false)).toBe('happy')
    expect(moodFor(1, 2, false)).toBe('sad')
  })
  it('stays calm when nothing was picked or the round was disputed', () => {
    expect(moodFor(null, 2, false)).toBe('idle')
    expect(moodFor(2, 2, true)).toBe('idle')
  })
})

describe('MUSIC_FILE: one track for each area', () => {
  it.each(Object.entries(MUSIC_FILE))('the %s music file is really in web/public/audio', (_area, file) => {
    expect(existsSync(new URL(`../public/audio/${file}`, import.meta.url))).toBe(true)
  })
})
