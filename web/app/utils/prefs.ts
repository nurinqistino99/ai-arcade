// Settings remembered on this device (docs/UI_BRIEF.md 3 and 4.1). Sound and music start off: browsers block
// autoplay, and some players do not want noise.
export interface Prefs { motion: boolean; sound: boolean; music: boolean; volume: number }

export const DEFAULT_PREFS: Prefs = { motion: true, sound: false, music: false, volume: 0.3 }

/** Anything read back from storage, turned into valid settings. */
export function cleanPrefs(raw: unknown): Prefs {
  const given = raw && typeof raw === 'object' ? raw as Record<string, unknown> : {}
  const flag = (name: 'motion' | 'sound' | 'music') => typeof given[name] === 'boolean' ? given[name] as boolean : DEFAULT_PREFS[name]
  const volume = typeof given.volume === 'number' && Number.isFinite(given.volume)
    ? Math.min(1, Math.max(0, given.volume)) : DEFAULT_PREFS.volume
  return { motion: flag('motion'), sound: flag('sound'), music: flag('music'), volume }
}
