import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { ANSWERS, COLOURS, GAME_THEME, STATUS, TEXT_ON_NIGHT, WHITE_TEXT_ON, contrast } from '../app/utils/theme'

// WCAG AA: normal text needs a contrast of at least 4.5 to 1 against its background.
const AA = 4.5

describe('contrast: the WCAG formula', () => {
  it('gives the known answers for black and white', () => {
    expect(contrast('#000000', '#ffffff')).toBeCloseTo(21, 1)
    expect(contrast('#ffffff', '#ffffff')).toBeCloseTo(1, 5)
  })
})

describe('colours are readable for every age', () => {
  it.each(TEXT_ON_NIGHT)('%s text is readable on the midnight background', (name) => {
    for (const background of [COLOURS.night, COLOURS.night2]) {
      expect(contrast(COLOURS[name], background)).toBeGreaterThanOrEqual(AA)
    }
  })
  it.each(WHITE_TEXT_ON)('white button text is readable on %s', (name) => {
    expect(contrast('#ffffff', COLOURS[name])).toBeGreaterThanOrEqual(AA)
  })
  it('each game accent is readable as text', () => {
    for (const game of Object.values(GAME_THEME)) {
      expect(contrast(COLOURS[game.accent], COLOURS.night)).toBeGreaterThanOrEqual(AA)
    }
  })
})

describe('colour is never the only signal', () => {
  it('the four quiz answers each have their own colour, shape and letter', () => {
    expect(ANSWERS.map(a => a.letter)).toEqual(['A', 'B', 'C', 'D'])
    for (const key of ['colour', 'shape'] as const) {
      expect(new Set(ANSWERS.map(a => a[key])).size).toBe(4)
    }
  })
  it('every status has an icon and a word as well as a colour', () => {
    for (const status of Object.values(STATUS)) {
      expect(status.icon.length).toBeGreaterThan(0)
      expect(status.word.length).toBeGreaterThan(0)
      expect(contrast(COLOURS[status.colour], COLOURS.night)).toBeGreaterThanOrEqual(AA)
    }
  })
})

describe('one source of truth for colours', () => {
  it('the CSS theme uses the same values as theme.ts', () => {
    const css = readFileSync(new URL('../app/assets/css/main.css', import.meta.url), 'utf-8')
    for (const [name, value] of Object.entries(COLOURS)) {
      const cssName = name.replace(/([a-z])([0-9A-Z])/g, '$1-$2').toLowerCase()
      expect(css).toContain(`--color-${cssName}: ${value};`)
    }
  })
  it('the page loads its fonts from its own files, never from a font website', () => {
    const css = readFileSync(new URL('../app/assets/css/main.css', import.meta.url), 'utf-8')
    expect(css).not.toMatch(/fonts\.googleapis|fonts\.gstatic|@import url\(\s*["']?https?:/)
  })
})
