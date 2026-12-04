import type { Problem } from '~/types'

// Every call to the server goes through here. It always calls our own /api (never the gateway directly),
// turns any error into one Problem shape, and if the 15-minute sign-in has run out, renews it once.
export function useApi() {
  async function call<T>(path: string, options: { method?: 'GET' | 'POST'; body?: unknown } = {}, retried = false): Promise<T> {
    try {
      return await $fetch<T>('/api/' + path, { method: options.method ?? 'GET', body: options.body as any })
    } catch (error: any) {
      const status: number = error?.response?.status ?? 0
      if (status === 401 && !retried && !path.startsWith('auth/')) {
        const renewed = await $fetch('/api/auth/refresh', { method: 'POST' }).then(() => true, () => false)
        if (renewed) return call<T>(path, options, true)
        await navigateTo({ path: '/login', query: { next: useRoute().fullPath } })
      }
      throw toProblem(error)
    }
  }
  // For answers that arrive word by word (a suspect talking). Same rules as call(): our own /api only,
  // one renewal of an expired sign-in, and errors in the one Problem shape.
  async function stream(path: string, body: unknown, onText: (text: string) => void, retried = false): Promise<void> {
    let answer: Response
    try {
      answer = await fetch('/api/' + path, {
        method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
      })
    } catch {
      throw toProblem(null)
    }
    if (answer.status === 401 && !retried) {
      const renewed = await $fetch('/api/auth/refresh', { method: 'POST' }).then(() => true, () => false)
      if (renewed) return stream(path, body, onText, true)
    }
    if (!answer.ok || !answer.body) {
      const data = await answer.json().catch(() => null)
      throw toProblem({ data, response: { status: answer.status, headers: answer.headers } })
    }
    const reader = answer.body.pipeThrough(new TextDecoderStream()).getReader()
    for (;;) {
      const { value, done } = await reader.read()
      if (done) break
      onText(value)
    }
  }

  return { call, stream }
}

// Remembers which game you were playing, so leaving for the picker and coming back carries on.
export function remembered(key: string) {
  return {
    get: () => localStorage.getItem('arcade:' + key),
    set: (id: string) => localStorage.setItem('arcade:' + key, id),
    forget: () => localStorage.removeItem('arcade:' + key),
  }
}

export function toProblem(error: any): Problem {
  const status: number = error?.response?.status ?? 0
  const data = error?.data ?? error?.response?._data
  const retry = Number(error?.response?.headers?.get?.('retry-after'))
  return {
    status,
    code: data?.code ?? (status ? 'error' : 'offline'),
    message: data?.message ?? (status ? 'Something went wrong. Please try again.' : 'Cannot reach the arcade. Check that it is running.'),
    retryAfter: Number.isFinite(retry) && retry > 0 ? retry : null,
  }
}
