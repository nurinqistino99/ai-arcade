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

// A picture for each food in the fridge, found by a word in its name ("2 tomatoes" -> tomato).
// Tofu has no emoji, so the page draws it ('tofu'). Food the list does not know gets a plain jar.
const FOOD: [string, string][] = [
  ['egg', '🥚'], ['rice', '🍚'], ['spinach', '🥬'], ['chicken', '🍗'], ['tomato', '🍅'], ['cheese', '🧀'],
  ['onion', '🧅'], ['pasta', '🍝'], ['noodle', '🍜'], ['milk', '🥛'], ['tofu', 'tofu'], ['carrot', '🥕'],
  ['potato', '🥔'], ['garlic', '🧄'], ['bread', '🍞'], ['butter', '🧈'], ['fish', '🐟'], ['beef', '🥩'],
  ['meat', '🥩'], ['shrimp', '🦐'], ['prawn', '🦐'], ['udang', '🦐'], ['crab', '🦀'], ['mushroom', '🍄'],
  ['corn', '🌽'], ['pepper', '🫑'], ['chili', '🌶️'], ['chilli', '🌶️'], ['cucumber', '🥒'], ['broccoli', '🥦'],
  ['apple', '🍎'], ['banana', '🍌'], ['lemon', '🍋'], ['lime', '🍋'], ['peanut', '🥜'], ['bean', '🫘'],
  ['avocado', '🥑'], ['lettuce', '🥬'], ['cabbage', '🥬'], ['bacon', '🥓'], ['sausage', '🌭'], ['honey', '🍯'],
]
export function foodPicture(item: string) {
  const name = item.toLowerCase()
  return FOOD.find(([word]) => name.includes(word))?.[1] ?? '🫙'
}

// The crowd's sound for the critic's score (the score comes from the server): 5 or less boo, 6-7 hmm, 8-10 yeay.
export type Reaction = 'boo' | 'hmm' | 'yeay'
export function reactionFor(score: number): Reaction {
  if (score <= 5) return 'boo'
  return score <= 7 ? 'hmm' : 'yeay'
}
