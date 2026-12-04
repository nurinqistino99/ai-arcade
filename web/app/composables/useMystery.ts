import type { Case, MysteryGame, Problem } from '~/types'

// Midnight Mansion in the browser. Every move goes to the game through /api; the reply is the whole
// game as the server sees it (clues, questions left, won or lost), and the page just shows it.
export function useMystery() {
  const { call, stream } = useApi()
  const saved = remembered('mystery')
  const story = ref<Case | null>(null)
  const game = ref<MysteryGame | null>(null)
  const problem = ref<Problem | null>(null)
  const busy = ref(false)
  const talking = ref('')  // the suspect's answer while it is still arriving

  const base = 'games/mystery/'
  const path = (action: string) => `${base}games/${game.value!.id}/${action}`

  async function attempt(work: () => Promise<void>) {
    problem.value = null
    busy.value = true
    try {
      await work()
    } catch (error) {
      problem.value = error as Problem
    } finally {
      busy.value = false
    }
  }

  const load = () => attempt(async () => {
    story.value = await call<Case>(base + 'case')
    const id = saved.get()
    if (id) {
      try {
        game.value = await call<MysteryGame>(`${base}games/${id}`)
      } catch {
        saved.forget()  // that game is gone (the game restarted, or another player signed in here)
      }
    }
  })

  const start = () => attempt(async () => {
    game.value = await call<MysteryGame>(base + 'games', { method: 'POST' })
    saved.set(game.value.id)
  })

  const ask = (suspect: string, question: string) => attempt(async () => {
    talking.value = ''
    try {
      await stream(path('ask/stream'), { suspect, question }, (text) => { talking.value += text })
    } finally {
      game.value = await call<MysteryGame>(`${base}games/${game.value!.id}`)
      talking.value = ''
    }
  })

  const act = (action: 'search' | 'files' | 'accuse' | 'confirm', body: object) => attempt(async () => {
    game.value = await call<MysteryGame>(path(action), { method: 'POST', body })
  })

  function leave() {
    saved.forget()
    game.value = null
  }

  return { story, game, problem, busy, talking, load, start, ask, act, leave }
}
