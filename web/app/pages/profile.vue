<script setup lang="ts">
import type { Achievement, MyResults, Problem, RecentGame } from '~/types'
import { resultText, timeAgo } from '~/utils/profile'

// The player's profile: avatar, username, Game ID, and their own finished games from GET /me/results.
// Every number comes from the server; the page only shows them.
const { me } = useSession()
const { avatar } = useAvatar()
const { call } = useApi()
const mine = ref<MyResults | null>(null)
const recent = ref<RecentGame[] | null>(null)
const badges = ref<Achievement[] | null>(null)
const problem = ref<Problem | null>(null)

onMounted(async () => {
  try {
    ;[mine.value, recent.value, badges.value] = await Promise.all([
      call<MyResults>('me/results'), call<RecentGame[]>('me/recent'), call<Achievement[]>('me/achievements'),
    ])
  } catch (error) {
    problem.value = error as Problem
  }
})

const gameOf = (id: string) => GAMES.find(game => game.id === id)
// A won case or a served dish is a win; a lost case or a refused dish is not; a quiz simply finishes.
const kindOf = (row: RecentGame) => row.outcome === 'won' || row.outcome === 'served' ? 'ok' : row.outcome === 'finished' ? 'info' : 'danger'
const earnedCount = computed(() => badges.value?.filter(badge => badge.earned).length ?? 0)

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
    <div class="grid gap-4 lg:grid-cols-[2fr_3fr]">
      <!-- Recent games: the last finished games, newest first, from GET /me/recent. -->
      <div class="glass p-5">
        <h2 class="font-display text-2xl font-bold">🕘 Recent games</h2>
        <div v-if="!recent && !problem" class="flex flex-col gap-2 mt-3" aria-hidden="true"><div v-for="n in 3" :key="n" class="skeleton h-12" /></div>
        <p v-else-if="recent && !recent.length" class="hint mt-2">No finished games yet. Finish a game and it shows up here.</p>
        <ol v-else-if="recent" class="timeline mt-3 flex flex-col gap-2">
          <li v-for="(row, index) in recent" :key="`${row.finished_at}${index}`" class="entry flex items-center gap-3 rounded-xl px-3 py-2" :data-game="row.game"
              :style="{ animationDelay: `${index * 60}ms` }">
            <span class="dot shrink-0 w-10 h-10 rounded-full flex items-center justify-center text-xl" aria-hidden="true">{{ gameOf(row.game)?.icon }}</span>
            <span class="flex-1 min-w-0">
              <strong class="block text-accent">{{ gameOf(row.game)?.title }}</strong>
              <span class="text-sm">{{ resultText(row.game, row.outcome, row.points, row.effort) }}</span>
              <span class="sm:hidden block hint text-xs">{{ timeAgo(row.finished_at) }}</span>
            </span>
            <span class="text-right shrink-0 hidden sm:block">
              <StatusBadge :kind="kindOf(row)">{{ row.outcome === 'finished' ? 'Finished' : row.outcome === 'won' ? 'Solved' : row.outcome === 'served' ? 'Served' : row.outcome === 'lost' ? 'Escaped' : 'Not served' }}</StatusBadge>
              <span class="block hint text-xs mt-1">{{ timeAgo(row.finished_at) }}</span>
            </span>
          </li>
        </ol>
      </div>

      <!-- Achievements: worked out by the server's code from finished games (GET /me/achievements). -->
      <div class="glass p-5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="font-display text-2xl font-bold">🏅 Achievements</h2>
          <span v-if="badges" class="badge text-quiz">{{ earnedCount }} / {{ badges.length }} earned</span>
        </div>
        <div v-if="!badges && !problem" class="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-3" aria-hidden="true"><div v-for="n in 6" :key="n" class="skeleton h-28" /></div>
        <ul v-else-if="badges" class="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-3">
          <li v-for="(badge, index) in badges" :key="badge.id" class="medal relative rounded-2xl p-3 text-center flex flex-col items-center gap-1"
              :class="badge.earned ? 'won' : 'locked'" :style="{ animationDelay: `${index * 50}ms` }">
            <span class="coin w-14 h-14 rounded-full flex items-center justify-center text-3xl" aria-hidden="true">{{ badge.earned ? badge.icon : '🔒' }}</span>
            <strong class="text-sm leading-tight">{{ badge.title }}</strong>
            <span class="text-xs text-white/75 leading-snug">{{ badge.text }}</span>
            <span v-if="!badge.earned" class="w-full mt-auto">
              <span class="block h-1.5 rounded-full bg-white/15 overflow-hidden" role="progressbar" :aria-valuenow="badge.progress" aria-valuemin="0" :aria-valuemax="badge.goal" :aria-label="`${badge.title}: ${badge.progress} of ${badge.goal}`">
                <span class="block h-full bg-cyan rounded-full" :style="{ width: `${(badge.progress / badge.goal) * 100}%` }" />
              </span>
              <span class="hint text-xs">{{ badge.progress }} / {{ badge.goal }}</span>
            </span>
            <StatusBadge v-else kind="ok">Earned</StatusBadge>
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* Recent games slide in one after another; achievements pop in, earned ones shine. */
.entry { background: rgb(255 255 255 / 0.05); border-left: 4px solid var(--accent); animation: slide 400ms both; }
.dot { background: color-mix(in srgb, var(--accent) 25%, transparent); box-shadow: 0 0 12px color-mix(in srgb, var(--accent) 50%, transparent); }
@keyframes slide { from { opacity: 0; transform: translateX(-12px); } }
.medal { border: 1px solid rgb(255 255 255 / 0.1); animation: pop 400ms cubic-bezier(.2, 1.4, .5, 1) both; }
@keyframes pop { from { opacity: 0; transform: scale(0.85); } }
.won { background: linear-gradient(160deg, rgb(250 204 21 / 0.18), rgb(124 58 237 / 0.18)); border-color: rgb(250 204 21 / 0.5); }
.won .coin { background: radial-gradient(circle at 35% 30%, #fef08a, #eab308 60%, #a16207); box-shadow: 0 0 18px rgb(250 204 21 / 0.55); position: relative; overflow: hidden; }
.won .coin::after { content: ''; position: absolute; inset: -50%; background: linear-gradient(115deg, transparent 40%, rgb(255 255 255 / 0.7) 50%, transparent 60%); animation: shine 3s ease-in-out infinite; }
@keyframes shine { from { transform: translateX(-60%); } to { transform: translateX(60%); } }
.locked { background: rgb(255 255 255 / 0.03); }
.locked .coin { background: rgb(255 255 255 / 0.08); filter: grayscale(1); }
</style>
