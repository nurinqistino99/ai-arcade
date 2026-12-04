<script setup lang="ts">
import type { Board, Problem } from '~/types'

const route = useRoute()
const { call } = useApi()
const game = computed(() => gameById(String(route.params.game)))
const board = ref<Board | null>(null)
const problem = ref<Problem | null>(null)

onMounted(async () => {
  if (!game.value) return
  try {
    board.value = await call<Board>('leaderboard/' + game.value.id)
  } catch (error) {
    problem.value = error as Problem
  }
})
</script>

<template>
  <section class="glass p-6 mt-4">
    <p v-if="!game">There is no game with that name. <NuxtLink to="/" class="underline">Back to Arcadia</NuxtLink></p>
    <template v-else>
      <h1 class="font-display text-3xl font-bold mb-4" :class="game.colour">{{ game.title }} leaderboard</h1>
      <ProblemBanner :problem="problem" />
      <BoardTable v-if="board" :board="board" :columns="game.columns" />
      <div class="flex gap-3 mt-4">
        <NuxtLink :to="`/games/${game.id}`" class="btn">Play {{ game.title }}</NuxtLink>
        <NuxtLink to="/leaderboards" class="btn btn-quiet">All leaderboards</NuxtLink>
      </div>
    </template>
  </section>
</template>
