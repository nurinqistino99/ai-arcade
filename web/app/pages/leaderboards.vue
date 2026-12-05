<script setup lang="ts">
import type { Board, GameName } from '~/types'

const { call } = useApi()
const boards = ref<Partial<Record<GameName, Board>>>({})

onMounted(() => Promise.all(GAMES.map(async (game) => {
  try {
    boards.value[game.id] = await call<Board>('leaderboard/' + game.id)
  } catch { /* shown as "not loaded" below */ }
})))
</script>

<template>
  <section>
    <h1 class="glow-title text-cyan font-display text-4xl sm:text-5xl font-extrabold my-6 text-center">🏆 Leaderboards</h1>
    <div class="grid gap-4 md:grid-cols-3">
      <article v-for="game in GAMES" :key="game.id" class="card" :data-game="game.id">
        <h2 class="font-display text-2xl font-bold mb-2 text-accent">{{ game.icon }} {{ game.title }}</h2>
        <BoardTable v-if="boards[game.id]" :board="boards[game.id]!" :columns="game.columns" />
        <div v-else class="flex flex-col gap-2" aria-hidden="true"><div class="skeleton h-5" /><div class="skeleton h-5 w-2/3" /></div>
        <NuxtLink :to="`/games/${game.id}/leaderboard`" class="underline hint inline-block mt-2 min-h-11 leading-[44px]">Full board</NuxtLink>
      </article>
    </div>
  </section>
</template>
