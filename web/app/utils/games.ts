import type { GameName } from '~/types'

// The three games as the picker and the leaderboards show them. Labels match the gateway's board columns.
// line and button are the portal words from docs/UI_BRIEF.md 5.3.
export const GAMES: { id: GameName; title: string; blurb: string; colour: string; columns: [string, string]; line: string; button: string; icon: string }[] = [
  { id: 'mystery', title: 'Midnight Mansion', blurb: 'Question the suspects, search the rooms, name the thief.', colour: 'text-mansion', columns: ['solved', 'questions'], line: 'Investigate the clues, question the suspects, and uncover the truth.', button: 'ENTER MYSTERY', icon: '🔍' },
  { id: 'kitchen', title: 'Fridge Wars', blurb: 'Tell the kitchen what is in your fridge. The AI chefs cook, the critic scores.', colour: 'text-kitchen', columns: ['score', 'redos'], line: 'Hand your leftovers to an AI kitchen crew and impress the critic.', button: 'ENTER KITCHEN', icon: '🍳' },
  { id: 'quiz', title: 'Quiz Showdown', blurb: 'Five rounds against three AI contestants. Thirty seconds a question.', colour: 'text-quiz', columns: ['points', 'games'], line: 'Race three AI contestants and claim the champion title.', button: 'ENTER QUIZ', icon: '🎤' },
]

export function gameById(id: string) {
  return GAMES.find(game => game.id === id)
}
