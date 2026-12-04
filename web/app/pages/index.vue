<script setup lang="ts">
import type { Board, GameName, Health, Problem } from '~/types'

// The 2D game picker (the 3D lobby waits for Phase 17). It shows whether each game is running
// and the top 3 of each board.
const { call } = useApi()
const health = ref<Health | null>(null)
const boards = ref<Partial<Record<GameName, Board>>>({})
const problem = ref<Problem | null>(null)

onMounted(async () => {
  try {
    health.value = await call<Health>('health/games')
  } catch (error) {
    problem.value = error as Problem
  }
  await Promise.all(GAMES.map(async (game) => {
    try {
      boards.value[game.id] = await call<Board>('leaderboard/' + game.id)
    } catch { /* a missing board should not hide the game */ }
  }))
})
</script>

<template>
  <section>
    <h1 class="font-display text-4xl font-extrabold my-6 text-center">Pick a game</h1>
    <ProblemBanner :problem="problem" />
    <div class="grid gap-4 md:grid-cols-3">
      <article v-for="game in GAMES" :key="game.id" class="glass p-5 flex flex-col gap-3">
        <h2 class="font-display text-2xl font-bold" :class="game.colour">{{ game.title }}</h2>
        <p class="text-white/80 flex-1">{{ game.blurb }}</p>
        <p v-if="health" class="text-sm">
          <span v-if="health[game.id] === 'up'" class="text-green-300">● Running</span>
          <span v-else class="text-red-300">● Not running right now</span>
        </p>
        <NuxtLink :to="`/games/${game.id}`" class="btn text-center"
                  :class="{ 'opacity-50 pointer-events-none': health && health[game.id] !== 'up' }"
                  :aria-disabled="!!health && health[game.id] !== 'up'">Play</NuxtLink>
        <div v-if="boards[game.id]" class="text-sm">
          <h3 class="font-bold mb-1">Top 3</h3>
          <BoardTable :board="boards[game.id]!" :columns="game.columns" :limit="3" />
          <NuxtLink :to="`/games/${game.id}/leaderboard`" class="underline text-white/70">Full leaderboard</NuxtLink>
        </div>
      </article>
    </div>
  </section>
</template>
