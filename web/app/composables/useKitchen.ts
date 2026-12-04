import type { Order, Problem } from '~/types'

const POLL_MS = 2000  // cooking takes a while, so the page asks "is it ready?" every 2 seconds

// Fridge Wars in the browser. Placing an order starts the cooking on the server (202) and gives an
// order ID; the page then checks that order until it is served, refused or failed.
export function useKitchen() {
  const { call } = useApi()
  const saved = remembered('kitchen')
  const allergens = ref<string[]>([])
  const order = ref<Order | null>(null)
  const problem = ref<Problem | null>(null)
  const busy = ref(false)
  let timer: ReturnType<typeof setTimeout> | undefined

  const base = 'games/kitchen/'

  async function check() {
    if (!order.value) return
    try {
      order.value = await call<Order>(`${base}orders/${order.value.id}`)
    } catch (error) {
      problem.value = error as Problem
      if ((error as Problem).status === 404) { saved.forget(); order.value = null }
      return
    }
    if (order.value.status === 'running') timer = setTimeout(check, POLL_MS)
  }

  async function load() {
    try {
      allergens.value = (await call<{ allergens: string[] }>(base + 'allergens')).allergens
    } catch (error) {
      problem.value = error as Problem
    }
    const id = saved.get()
    if (id) {
      order.value = { id } as Order
      await check()
    }
  }

  async function place(form: { ingredients: string[]; allergies: string[]; servings: number }) {
    problem.value = null
    busy.value = true
    try {
      order.value = await call<Order>(base + 'orders', { method: 'POST', body: form })
      saved.set(order.value.id)
      timer = setTimeout(check, POLL_MS)
    } catch (error) {
      problem.value = error as Problem
    } finally {
      busy.value = false
    }
  }

  function newOrder() {
    clearTimeout(timer)
    saved.forget()
    order.value = null
  }

  onUnmounted(() => clearTimeout(timer))
  return { allergens, order, problem, busy, load, place, newOrder }
}
