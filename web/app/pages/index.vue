<script setup lang="ts">
import type { Board, GameName, Health, Problem } from '~/types'

// Arcadia World: the walkable plaza (ArcadiaPlaza), then the same three portals as simple cards. Each shows whether its game is running (from /health/games)
// and a hologram of the top 3 on its real leaderboard. No rows are made up: an empty board says so.
const { call } = useApi()
const { me } = useSession()
const { avatar } = useAvatar()
const { play } = useSound()
const health = ref<Health | null>(null)
const boards = ref<Partial<Record<GameName, Board>>>({})
const problem = ref<Problem | null>(null)

// A game that is still starting can miss the gateway's quick health check, so while any game shows as closed
// the lobby asks again every 10 seconds (and at once from the portal's "check again" button).
const RECHECK_MS = 10_000
let recheck: ReturnType<typeof setInterval> | undefined
async function checkHealth() {
  try {
    health.value = await call<Health>('health/games')
    problem.value = null
  } catch (error) {
    problem.value = error as Problem
  }
  const anyClosed = !health.value || Object.values(health.value).some(state => state !== 'up')
  if (anyClosed && !recheck) recheck = setInterval(checkHealth, RECHECK_MS)
  if (!anyClosed && recheck) { clearInterval(recheck); recheck = undefined }
}
onUnmounted(() => clearInterval(recheck))

onMounted(async () => {
  await checkHealth()
  await Promise.all(GAMES.map(async (game) => {
    try {
      boards.value[game.id] = await call<Board>('leaderboard/' + game.id)
    } catch { /* a missing board should not hide the game */ }
  }))
})

const running = (id: GameName) => !health.value || health.value[id] === 'up'
</script>

<template>
  <section class="py-4">
    <div class="flex flex-col sm:flex-row items-center justify-center gap-4 text-center sm:text-left mb-6">
      <AvatarFigure :avatar="avatar" :size="90" class="float" />
      <div>
        <p class="font-display text-cyan tracking-[0.25em] text-sm">ARCADIA WORLD</p>
        <h1 class="glow-title font-display text-4xl sm:text-5xl font-extrabold">Welcome, {{ me?.username }}!</h1>
        <p class="text-lilac text-lg">Pick a portal and step inside.</p>
      </div>
    </div>

    <ProblemBanner :problem="problem" />

    <ArcadiaPlaza :health="health" class="mb-6" @recheck="checkHealth" />
    <h2 class="font-display text-2xl font-bold mb-3 text-center">Or pick a portal card</h2>

    <div class="grid gap-5 md:grid-cols-3">
      <article v-for="game in GAMES" :key="game.id" class="card card-pick flex flex-col gap-3 text-center" :data-game="game.id">
        <!-- The portal: a glowing ring with the game's icon floating inside. -->
        <div aria-hidden="true" class="mx-auto my-2 w-32 h-40 rounded-t-full border-4 flex items-center justify-center text-6xl"
             style="border-color: var(--accent); box-shadow: 0 0 30px var(--accent), inset 0 0 30px color-mix(in srgb, var(--accent) 40%, transparent); background: radial-gradient(circle, color-mix(in srgb, var(--accent) 25%, transparent), transparent 70%)">
          <span class="float">{{ game.icon }}</span>
        </div>
        <h2 class="font-display text-3xl font-extrabold text-accent">{{ game.title }}</h2>
        <p class="flex-1">{{ game.line }}</p>
        <p v-if="health">
          <StatusBadge v-if="running(game.id)" kind="ok">Open</StatusBadge>
          <span v-else class="flex flex-col items-center gap-1">
            <StatusBadge kind="danger">Closed right now</StatusBadge>
            <button class="underline hint min-h-11" @click="checkHealth">Check again</button>
          </span>
        </p>
        <NuxtLink :to="`/games/${game.id}`" class="btn btn-game btn-lg"
                  :class="{ 'pointer-events-none opacity-50': !running(game.id) }"
                  :aria-disabled="!running(game.id)" @click="play('whoosh')">{{ game.button }}</NuxtLink>
        <div class="glass p-3 text-left text-sm">
          <h3 class="font-bold text-accent mb-1">🏆 Top 3</h3>
          <BoardTable v-if="boards[game.id]" :board="boards[game.id]!" :columns="game.columns" :limit="3" />
          <p v-else class="hint">The board is not loaded.</p>
          <NuxtLink :to="`/games/${game.id}/leaderboard`" class="underline hint inline-block mt-1 min-h-11 leading-[44px]">Full leaderboard</NuxtLink>
        </div>
      </article>
    </div>
  </section>
</template>
