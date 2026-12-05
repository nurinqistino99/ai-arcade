// Display helpers for Quiz Showdown. The scores and the winners always come from the server;
// these only decide where each one stands on the screen.

export type Standing = { id: string; points: number; place: number }
export type Mood = 'idle' | 'happy' | 'sad'

// Highest score first. The same score shares a place, and the next score gets the next place
// (50, 50, 50, 0 -> places 1, 1, 1, 2), so the podium is never left half empty by a tie.
export function places(scores: Record<string, number>): Standing[] {
  const rows = Object.entries(scores).sort(([a, x], [b, y]) => y - x || a.localeCompare(b))
  const distinct = [...new Set(rows.map(([, points]) => points))]
  return rows.map(([id, points]) => ({ id, points, place: distinct.indexOf(points) + 1 }))
}

// The three podium steps, in the order they stand: 2nd on the left, 1st in the middle, 3rd on the right.
export function podium<Row extends Standing>(standings: Row[]) {
  return [2, 1, 3]
    .map(place => ({ place, rows: standings.filter(row => row.place === place) }))
    .filter(step => step.rows.length > 0)
}

// How a contestant reacts when the picks are shown: cheers if right, droops if wrong.
export function moodFor(choice: number | null, correct: number, disputed: boolean): Mood {
  if (choice === null || disputed) return 'idle'
  return choice === correct ? 'happy' : 'sad'
}
