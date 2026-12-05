// The Arcadia World plaza (decoration only). Positions are percent across the plaza, 0 = left edge, 100 = right edge.
import type { GameName } from '~/types'

export const PORTAL_SPOTS: { game: GameName; x: number }[] = [
  { game: 'mystery', x: 17 }, { game: 'kitchen', x: 50 }, { game: 'quiz', x: 83 },
]
export const START = 50
const STEP = 4 // percent per key press
const REACH = 9 // how close (in percent) counts as "at the portal"

/** One step left (-1) or right (+1), kept inside the plaza. */
export function step(x: number, direction: -1 | 1) {
  return Math.min(100, Math.max(0, x + direction * STEP))
}

/** The portal the avatar is standing at, or null when it is between portals. */
export function nearestPortal(x: number): GameName | null {
  return PORTAL_SPOTS.find(spot => Math.abs(spot.x - x) <= REACH)?.game ?? null
}
