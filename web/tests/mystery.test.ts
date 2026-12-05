import { describe, expect, it } from 'vitest'
import { speakerOf } from '../app/utils/mystery'

const SUSPECTS = [{ id: 's1', name: 'Victor Hale' }, { id: 's4', name: 'Lily Chen' }]

// Who said a line in the case notes, so the page can draw the right character next to it.
describe('speakerOf', () => {
  it('finds the suspect by the name the game wrote', () => {
    expect(speakerOf('Lily Chen', SUSPECTS)).toBe('s4')
  })
  it.each([['Detective', 'detective'], ['Narrator', 'narrator'], ['Clue', 'clue'], ['Case files', 'files']])('%s is %s', (who, kind) => {
    expect(speakerOf(who, SUSPECTS)).toBe(kind)
  })
  it('treats anyone else as the narrator', () => {
    expect(speakerOf('Somebody new', SUSPECTS)).toBe('narrator')
  })
})
