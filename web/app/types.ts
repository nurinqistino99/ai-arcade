// Shapes of the gateway's answers, as the tests and Phase 9 showed them. The page only shows these;
// it never calculates a score or a verdict itself.

export interface Me { username: string; game_id: string }
export interface Problem { status: number; code: string; message: string; retryAfter: number | null }
export type GameName = 'mystery' | 'kitchen' | 'quiz'
export type Health = Record<GameName, 'up' | 'down'>
// GET /me/results: the player's own finished games per game (wins is null for the quiz: it has no win or loss).
export interface GameTotals { finished: number; wins: number | null; points: number; effort: number }
export type MyResults = Record<GameName, GameTotals>
export interface Report { game_ref: string; outcome: string; points: number; effort: number }

// --- Midnight Mansion ---
export interface Suspect { id: string; name: string; role: string; alibi: string; voice?: string }
export interface Place { id: string; name: string }
export interface Case { title: string; intro: string; suspects: Suspect[]; rooms: Place[]; weapons: Place[] }
export interface Line { who: string; text: string }
export interface Pending { suspect: string; weapon: string; question: string }
export interface MysteryGame {
  id: string; title: string; status: 'playing' | 'won' | 'lost'; history: Line[]
  clues: { id: string; text: string; room?: string }[]; searched: string[]; questions_left: number
  pending: Pending | null; accused: unknown; report: Report | null
}

// --- Fridge Wars ---
export interface Recipe { title: string; ingredients: string[]; steps: string[] }
export interface Dish {
  attempt: number; recipe: Recipe; nutrition: { calories_per_serving: number; tip: string }
  score: number; comment: string; improvement: string
}
export interface Order {
  id: string; status: 'running' | 'served' | 'refused' | 'failed'; progress: string[]; attempts: number
  rejected: string[]; rounds: { attempt: number; score: number; comment: string }[]
  dish: Dish | null; best: Dish | null; message: string; report: Report | null
}

// --- Quiz Showdown ---
export interface Pick { id: string; name: string; choice: number; reason: string }
export interface Round {
  round: number; question: string; options: string[]; correct: number; disputed: boolean
  host: string; yours: number | null; picks: Pick[]
}
export interface QuizGame {
  id: string; topic: string; round: number; rounds_total: number; status: 'playing' | 'finished'; stopped: boolean
  current: { question: string; options: string[] } | null; seconds_left: number | null; answered: boolean
  scores: Record<string, number>; names: Record<string, string>; rounds: Round[]
  result: { winners: string[]; points: number } | null; report: Report | null
}

// --- Leaderboards ---
export type BoardRow = { rank: number; username: string; game_id: string } & Record<string, number | string>
export interface Board { game: GameName; rule: string; top: BoardRow[]; you: BoardRow | null }

// GET /me/recent: the player's last finished games, newest first.
export interface RecentGame { game: GameName; outcome: string; points: number; effort: number; finished_at: string }
// GET /me/achievements: every badge, with progress; the server's code decides which are earned.
export interface Achievement { id: string; icon: string; title: string; text: string; goal: number; progress: number; earned: boolean }
