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
    <h1 class="font-display text-4xl font-extrabold my-6 text-center">Leaderboards</h1>
    <div class="grid gap-4 md:grid-cols-3">
      <article v-for="game in GAMES" :key="game.id" class="glass p-5">
        <h2 class="font-display text-2xl font-bold mb-2" :class="game.colour">{{ game.title }}</h2>
        <BoardTable v-if="boards[game.id]" :board="boards[game.id]!" :columns="game.columns" />
        <p v-else class="text-white/60">Not loaded yet.</p>
      </article>
    </div>
  </section>
</template>
