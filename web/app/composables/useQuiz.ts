import type { Problem, QuizGame } from '~/types'

const GRACE_SECONDS = 3  // wait a little past zero so the server agrees the time is up before we close the round

// Quiz Showdown in the browser. The countdown here is only a display: the server timed the question
// and decides if an answer was in time and who scores.
export function useQuiz() {
  const { call } = useApi()
  const saved = remembered('quiz')
  const topics = ref<string[]>([])
  const game = ref<QuizGame | null>(null)
  const problem = ref<Problem | null>(null)
  const busy = ref(false)
  const left = ref(0)
  let ticker: ReturnType<typeof setInterval> | undefined
  let closer: ReturnType<typeof setTimeout> | undefined

  const base = 'games/quiz/'
  const path = (action = '') => `${base}games/${game.value!.id}${action ? '/' + action : ''}`

  function show(next: QuizGame) {
    game.value = next
    clearInterval(ticker)
    clearTimeout(closer)
    if (!next.current) return
    if (next.answered) { closer = setTimeout(finish, 0); return }  // you answered: nothing left to wait for
    left.value = next.seconds_left ?? 0
    ticker = setInterval(() => {
      left.value = Math.max(0, left.value - 1)
      if (left.value === 0) {
        clearInterval(ticker)
        closer = setTimeout(finish, GRACE_SECONDS * 1000)
      }
    }, 1000)
  }

  async function attempt(work: () => Promise<QuizGame>) {
    problem.value = null
    busy.value = true
    try {
      show(await work())
    } catch (error) {
      problem.value = error as Problem
    } finally {
      busy.value = false
    }
  }

  async function load() {
    try {
      topics.value = (await call<{ topics: string[] }>(base + 'topics')).topics
    } catch (error) {
      problem.value = error as Problem
    }
    const id = saved.get()
    if (id) {
      try {
        show(await call<QuizGame>(`${base}games/${id}`))
      } catch {
        saved.forget()
      }
    }
  }

  const start = (topic: string) => attempt(async () => {
    const created = await call<QuizGame>(base + 'games', { method: 'POST', body: { topic } })
    saved.set(created.id)
    return created
  })
  const next = () => attempt(() => call<QuizGame>(path('next'), { method: 'POST' }))
  const answer = (choice: number) => attempt(() => call<QuizGame>(path('answer'), { method: 'POST', body: { choice } }))
  const finish = () => attempt(() => call<QuizGame>(path('finish'), { method: 'POST' }))

  function leave() {
    clearInterval(ticker)
    clearTimeout(closer)
    saved.forget()
    game.value = null
  }

  onUnmounted(() => { clearInterval(ticker); clearTimeout(closer) })
  return { topics, game, problem, busy, left, load, start, next, answer, finish, leave }
}
