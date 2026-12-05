// Words for the profile page. The numbers all come from the server (GET /me/recent, GET /me/achievements).

// What one finished game means, in plain words. Points and effort mean: mystery 1 if solved / questions used;
// kitchen critic score / redos; quiz points.
export function resultText(game: string, outcome: string, points: number, effort: number) {
  if (game === 'mystery') return outcome === 'won' ? `Case solved in ${effort} question${effort === 1 ? '' : 's'}` : 'The culprit got away'
  if (game === 'kitchen') {
    if (outcome !== 'served') return 'Not served'
    return `Served · ${points}/10 · ${effort === 0 ? 'no redos' : `${effort} redo${effort === 1 ? '' : 's'}`}`
  }
  return `${points} points`
}

// "5 min ago", "yesterday"... from the time the server saved the game.
export function timeAgo(when: string, now = new Date()) {
  const seconds = Math.max(0, (now.getTime() - new Date(when).getTime()) / 1000)
  if (seconds < 60) return 'just now'
  if (seconds < 3600) return `${Math.floor(seconds / 60)} min ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} h ago`
  const days = Math.floor(seconds / 86400)
  return days === 1 ? 'yesterday' : `${days} days ago`
}
