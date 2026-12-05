// The Arcadia World design tokens (docs/UI_BRIEF.md section 4). main.css repeats these colours in its @theme block
// so Tailwind classes like text-cyan work; tests/theme.test.ts checks that both lists match and that text is readable.
import type { GameName } from '~/types'

export const COLOURS = {
  night: '#0b1026', // the midnight navy background
  night2: '#131a3a', // panels a little lighter than the background
  purple: '#7c3aed', // electric purple: button and glow colour (dark enough for white text)
  neon: '#2563eb', // neon blue: the other end of the button gradient
  lilac: '#c4b5fd', // purple when it is used for text
  cyan: '#22d3ee',
  magenta: '#e879f9',
  mansion: '#a78bfa', // moonlit violet
  kitchen: '#fb923c', // warm tangerine
  quiz: '#facc15', // gold spotlight
  ok: '#4ade80',
  warn: '#fbbf24',
  danger: '#f87171',
  dangerBg: '#b91c1c', // a red button with white text
  answerA: '#b91c1c',
  answerB: '#1d4ed8',
  answerC: '#a16207',
  answerD: '#15803d',
} as const

export type ColourName = keyof typeof COLOURS

// Colours used for words on the dark background, and colours used behind white words.
export const TEXT_ON_NIGHT: ColourName[] = ['lilac', 'cyan', 'magenta', 'mansion', 'kitchen', 'quiz', 'ok', 'warn', 'danger']
export const WHITE_TEXT_ON: ColourName[] = ['purple', 'neon', 'dangerBg', 'answerA', 'answerB', 'answerC', 'answerD']

// Each game's own accent and icon.
export const GAME_THEME: Record<GameName, { accent: ColourName; icon: string }> = {
  mystery: { accent: 'mansion', icon: '🔍' },
  kitchen: { accent: 'kitchen', icon: '🍳' },
  quiz: { accent: 'quiz', icon: '🎤' },
}

// Quiz answers: a colour AND a shape AND a letter, so a colour-blind player can still tell them apart.
export type Shape = 'triangle' | 'circle' | 'square' | 'star'
export const ANSWERS: { letter: 'A' | 'B' | 'C' | 'D'; colour: ColourName; shape: Shape }[] = [
  { letter: 'A', colour: 'answerA', shape: 'triangle' },
  { letter: 'B', colour: 'answerB', shape: 'circle' },
  { letter: 'C', colour: 'answerC', shape: 'square' },
  { letter: 'D', colour: 'answerD', shape: 'star' },
]

// Status messages: never colour alone, always an icon and a word too.
export type StatusKind = 'ok' | 'warn' | 'danger' | 'info'
export const STATUS: Record<StatusKind, { icon: string; word: string; colour: ColourName }> = {
  ok: { icon: '✔', word: 'Done', colour: 'ok' },
  warn: { icon: '⚠', word: 'Careful', colour: 'warn' },
  danger: { icon: '✖', word: 'Problem', colour: 'danger' },
  info: { icon: 'ℹ', word: 'Note', colour: 'cyan' },
}

// WCAG contrast ratio between two #rrggbb colours: 1 (same) to 21 (black on white).
function luminance(hex: string) {
  const [r, g, b] = [1, 3, 5].map((start) => {
    const value = parseInt(hex.slice(start, start + 2), 16) / 255
    return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4
  }) as [number, number, number]
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

export function contrast(a: string, b: string) {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number]
  return (light + 0.05) / (dark + 0.05)
}
