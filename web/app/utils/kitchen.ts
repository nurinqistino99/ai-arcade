// Fridge Wars decoration helpers. They only read the progress lines the kitchen job writes (kitchen/flow.py).
export type Station = 'pantry' | 'stove' | 'counter' | 'judge'

export const STATIONS: { id: Station; name: string; place: string; icon: string }[] = [
  { id: 'pantry', name: 'Pantry Inspector', place: 'Fridge', icon: '🧊' },
  { id: 'stove', name: 'Chef', place: 'Stove', icon: '🍳' },
  { id: 'counter', name: 'Nutritionist', place: 'Counter', icon: '🥗' },
  { id: 'judge', name: 'Critic', place: "Judge's table", icon: '⭐' },
]

const STARTS: [string, Station][] = [['Inspector:', 'pantry'], ['Chef:', 'stove'], ['Allergy check:', 'counter'], ['Critic:', 'judge']]

/** The station a progress line comes from, or null (for example "Served!"). */
export function stationOf(line: string | undefined): Station | null {
  return STARTS.find(([start]) => line?.startsWith(start))?.[1] ?? null
}

/** "2/3" from the latest "Chef: cooking attempt 2 of 3." line: the count and the limit both come from the server. */
export function attemptText(progress: string[]) {
  for (const line of [...progress].reverse()) {
    const found = /^Chef: cooking attempt (\d+) of (\d+)/.exec(line)
    if (found) return `${found[1]}/${found[2]}`
  }
  return ''
}

/** The latest thing one station reported ("Chef: cooking attempt 2 of 3." gives "cooking attempt 2 of 3."). */
export function lastLineFor(progress: string[], station: Station) {
  const line = [...progress].reverse().find(item => stationOf(item) === station)
  return line ? line.slice(line.indexOf(':') + 1).trim() : ''
}
