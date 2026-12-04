import type { GameName } from '~/types'

// The three games as the picker and the leaderboards show them. Labels match the gateway's board columns.
export const GAMES: { id: GameName; title: string; blurb: string; colour: string; columns: [string, string] }[] = [
  { id: 'mystery', title: 'Midnight Mansion', blurb: 'Question the suspects, search the rooms, name the thief.', colour: 'text-mansion', columns: ['solved', 'questions'] },
  { id: 'kitchen', title: 'Fridge Wars', blurb: 'Tell the kitchen what is in your fridge. The AI chefs cook, the critic scores.', colour: 'text-kitchen', columns: ['score', 'redos'] },
  { id: 'quiz', title: 'Quiz Showdown', blurb: 'Five rounds against three AI contestants. Thirty seconds a question.', colour: 'text-quiz', columns: ['points', 'games'] },
]

export function gameById(id: string) {
  return GAMES.find(game => game.id === id)
}
