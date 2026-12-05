<script setup lang="ts">
import type { MyResults, Problem } from '~/types'

// The player's profile: avatar, username, Game ID, and their own finished games from GET /me/results.
// Every number comes from the server; the page only shows them.
const { me } = useSession()
const { avatar } = useAvatar()
const { call } = useApi()
const mine = ref<MyResults | null>(null)
const problem = ref<Problem | null>(null)

onMounted(async () => {
  try {
    mine.value = await call<MyResults>('me/results')
  } catch (error) {
    problem.value = error as Problem
  }
})

// What "points" and "effort" mean in each game (the same words as the leaderboards).
const WORDS: Record<string, { wins: string; points: string; effort: string }> = {
  mystery: { wins: 'Cases solved', points: 'Points', effort: 'Questions asked' },
  kitchen: { wins: 'Dishes served', points: 'Critic score total', effort: 'Redos' },
  quiz: { wins: '', points: 'Points', effort: 'Total effort' },
}
</script>

<template>
  <section class="py-4 flex flex-col gap-6">
    <div class="glass p-6 flex flex-col sm:flex-row items-center gap-6">
      <AvatarFigure :avatar="avatar" :size="120" />
      <div class="text-center sm:text-left">
        <h1 class="glow-title font-display text-4xl font-extrabold">{{ me?.username }}</h1>
        <p class="text-cyan text-lg">Game ID: <strong>{{ me?.game_id }}</strong></p>
        <div class="flex flex-wrap gap-2 mt-3 justify-center sm:justify-start">
          <NuxtLink to="/avatar" class="btn btn-quiet">Change avatar</NuxtLink>
          <NuxtLink to="/settings" class="btn btn-quiet">Settings</NuxtLink>
        </div>
      </div>
    </div>

    <ProblemBanner :problem="problem" />
    <div v-if="!mine && !problem" class="grid gap-4 md:grid-cols-3" aria-hidden="true">
      <div v-for="n in 3" :key="n" class="skeleton h-40" />
    </div>
    <div v-if="mine" class="grid gap-4 md:grid-cols-3">
      <article v-for="game in GAMES" :key="game.id" class="card" :data-game="game.id">
        <h2 class="font-display text-2xl font-bold text-accent">{{ game.icon }} {{ game.title }}</h2>
        <p v-if="!mine[game.id].finished" class="my-3">No finished games yet. Be the first champion!</p>
        <dl v-else class="grid grid-cols-2 gap-x-3 gap-y-1 my-3">
          <dt>Games finished</dt><dd class="font-bold text-right">{{ mine[game.id].finished }}</dd>
          <template v-if="mine[game.id].wins !== null">
            <dt>{{ WORDS[game.id]!.wins }}</dt><dd class="font-bold text-right">{{ mine[game.id].wins }}</dd>
          </template>
          <dt>{{ WORDS[game.id]!.points }}</dt><dd class="font-bold text-right">{{ mine[game.id].points }}</dd>
          <dt>{{ WORDS[game.id]!.effort }}</dt><dd class="font-bold text-right">{{ mine[game.id].effort }}</dd>
        </dl>
        <div class="flex flex-wrap gap-2">
          <NuxtLink :to="`/games/${game.id}`" class="btn btn-game">Play</NuxtLink>
          <NuxtLink :to="`/games/${game.id}/leaderboard`" class="btn btn-quiet">Leaderboard</NuxtLink>
        </div>
      </article>
    </div>
    <p class="hint">Only finished games are counted. A game left half-way is not on your profile or the leaderboards.</p>
    <div class="grid gap-4 md:grid-cols-2">
      <div class="glass p-5">
        <h2 class="font-display text-xl font-bold">🕘 Recent games</h2>
        <p class="hint mt-1">Coming soon: the server keeps your totals, not a list of each game yet.</p>
      </div>
      <div class="glass p-5">
        <h2 class="font-display text-xl font-bold">🏅 Achievements</h2>
        <p class="hint mt-1">Coming soon: the server does not track achievements yet, so none are shown (no made-up badges).</p>
      </div>
    </div>
  </section>
</template>
