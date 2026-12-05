<script setup lang="ts">
import { ANSWERS, COLOURS } from '~/utils/theme'

const { topics, game, problem, busy, left, load, start, next, answer, finish, leave } = useQuiz()
const { play } = useSound()
const topic = ref('')
const LETTERS = ['A', 'B', 'C', 'D']
const lastRound = computed(() => game.value?.rounds.at(-1) ?? null)
// The scores use your Game ID as your name; anything that is not a contestant is you.
const scoreName = (id: string) => (game.value?.names[id] ? game.value.names[id] : 'You')

onMounted(load)

// The timer ring: the full circle is the time the server gave when the question appeared; it only counts down.
// Whether an answer is in time is decided by the server, never by this ring.
const full = ref(1)
watch(() => game.value?.current?.question, () => { full.value = Math.max(1, left.value) })
const ringLeft = computed(() => Math.min(1, left.value / full.value))
watch(left, (seconds) => { if (seconds === 0 && game.value?.current && !game.value.answered) play('buzz') })

// The podium: the server's scores, highest first (display order only; the winners come from the server).
const standings = computed(() => Object.entries(game.value?.scores ?? {})
  .map(([id, points]) => ({ id, name: scoreName(id), points }))
  .sort((a, b) => b.points - a.points))
const iWon = computed(() => !!game.value?.result?.winners.some(id => !game.value?.names[id]))
const MEDALS = ['🥇', '🥈', '🥉', '🎗️']
// A face for each contestant, by the ID the server uses (rookie, professor, joker); you are 🙋.
const CAST: Record<string, string> = { rookie: '🧑‍🎓', professor: '👩‍🏫', joker: '🤡' }
const face = (id: string) => CAST[id] ?? '🙋'
const PERSONALITY: Record<string, string> = {
  rookie: 'Eager and quick, sometimes too quick.', professor: 'Careful and clever, loves a fact.', joker: 'Here for the puns, not always the points.',
}

function pick(index: number) {
  play('click')
  answer(index)
}
</script>

<template>
  <section class="mt-2 flex flex-col gap-4" data-game="quiz">
    <header class="glass p-5 relative overflow-hidden">
      <div aria-hidden="true" class="absolute inset-x-0 -top-10 h-24 opacity-30"
           style="background: radial-gradient(ellipse at 20% 0, var(--accent), transparent 60%), radial-gradient(ellipse at 80% 0, var(--color-magenta), transparent 60%)" />
      <p class="relative font-display text-accent tracking-[0.25em] text-sm">QUIZ SHOWDOWN</p>
      <h1 class="relative glow-title font-display text-3xl sm:text-4xl font-extrabold text-accent">Race three AI contestants</h1>
      <div v-if="game" class="relative mt-2 flex flex-wrap items-center gap-3">
        <span>Topic: <strong>{{ game.topic }}</strong></span>
        <span class="flex gap-1" :aria-label="`Round ${game.round} of ${game.rounds_total}`">
          <span v-for="n in game.rounds_total" :key="n" aria-hidden="true" class="w-6 h-2 rounded-full"
                :class="n < game.round || (n === game.round && !game.current) ? 'bg-quiz' : n === game.round ? 'bg-cyan' : 'bg-white/20'" />
        </span>
        <span class="hint">Round {{ game.round }} of {{ game.rounds_total }}</span>
      </div>
    </header>

    <GameTutorial game="quiz" :steps="[
      { icon: '🎤', text: 'Pick a topic. You play five rounds against the Rookie, the Professor and the Joker.' },
      { icon: '⏱️', text: 'Each question has a timer. Pick A, B, C or D before it runs out.' },
      { icon: '🏆', text: 'After each round you see all the picks and the right answer. Most points wins!' },
    ]" />
    <ProblemBanner :problem="problem" />

    <form v-if="!game" class="glass p-5 flex flex-col gap-4" @submit.prevent="start(topic)">
      <div class="grid grid-cols-3 gap-3 text-center" aria-hidden="true">
        <div v-for="(icon, role) in CAST" :key="role" class="card">
          <p class="text-5xl float">{{ icon }}</p><p class="font-bold capitalize">The {{ role }}</p><p class="hint text-sm">{{ PERSONALITY[role] }}</p>
        </div>
      </div>
      <fieldset>
        <legend class="font-display text-2xl font-bold mb-2">Choose a topic</legend>
        <div class="flex flex-wrap gap-2">
          <label v-for="name in topics" :key="name" class="chip cursor-pointer">
            <input v-model="topic" type="radio" name="topic" :value="name" class="sr-only"> {{ name }}
          </label>
        </div>
      </fieldset>
      <button class="btn btn-game btn-lg self-start" :disabled="busy || !topic">🎤 Start the show</button>
    </form>

    <template v-else>
      <!-- Podiums with the live scores from the server. -->
      <ul class="grid gap-3 grid-cols-2 md:grid-cols-4">
        <li v-for="row in standings" :key="row.id" class="card text-center py-3" :style="row.name === 'You' ? 'border-color: var(--color-cyan)' : ''">
          <p class="text-4xl" aria-hidden="true">{{ face(row.id) }}</p>
          <p class="font-bold">{{ row.name }}</p>
          <p class="font-display text-3xl font-extrabold text-accent">{{ row.points }}</p>
          <p class="hint">points</p>
        </li>
      </ul>

      <div v-if="game.current" class="glass p-5">
        <div class="flex items-center gap-4 mb-3">
          <!-- The timer ring counts down from the server's deadline. -->
          <div class="relative w-20 h-20 shrink-0" role="timer" :aria-label="`${left} seconds left`">
            <svg viewBox="0 0 36 36" class="w-20 h-20 -rotate-90" aria-hidden="true">
              <circle cx="18" cy="18" r="16" fill="none" stroke="rgb(255 255 255 / 0.15)" stroke-width="3" />
              <circle cx="18" cy="18" r="16" fill="none" :stroke="left <= 5 ? COLOURS.danger : COLOURS.quiz" stroke-width="3"
                      stroke-linecap="round" :stroke-dasharray="`${ringLeft * 100.5} 100.5`" />
            </svg>
            <span class="absolute inset-0 flex items-center justify-center font-display text-2xl font-extrabold" aria-hidden="true">{{ left }}</span>
          </div>
          <h2 class="text-xl sm:text-2xl font-bold">{{ game.current.question }}</h2>
        </div>
        <div class="grid gap-3 md:grid-cols-2">
          <button v-for="(option, index) in game.current.options" :key="index" class="btn btn-lg justify-start text-left font-sans text-base"
                  :style="{ background: COLOURS[ANSWERS[index]!.colour] }"
                  :disabled="busy || game.answered || left === 0" @click="pick(index)">
            <AnswerShape :shape="ANSWERS[index]!.shape" /> <span><strong>{{ LETTERS[index] }}.</strong> {{ option }}</span>
          </button>
        </div>
        <p v-if="game.answered" class="mt-3"><StatusBadge kind="ok">Locked in</StatusBadge> Waiting for the round to close…</p>
        <p v-else-if="left === 0" class="mt-3"><StatusBadge kind="warn">Time is up</StatusBadge> Waiting for the round to close…</p>
      </div>

      <!-- The reveal: AI picks flip over one by one, then the answer the server sent after the round closed. -->
      <div v-if="lastRound && !game.current" class="glass p-5" aria-live="polite">
        <h2 class="font-display text-xl font-bold">Round {{ lastRound.round }}: {{ lastRound.question }}</h2>
        <ul class="grid gap-2 sm:grid-cols-3 mt-3">
          <li v-for="(choice, index) in lastRound.picks" :key="choice.id" class="card flip text-sm" :style="{ animationDelay: `${index * 350}ms` }">
            <strong>{{ face(choice.id) }} {{ choice.name }}</strong> chose
            <strong>{{ LETTERS[choice.choice] }}</strong> {{ choice.choice === lastRound.correct ? '✔' : '✖' }}<br>
            <span class="hint">{{ choice.reason }}</span>
          </li>
        </ul>
        <p class="mt-3 text-lg flip" style="animation-delay: 1100ms">
          Answer: <strong class="text-ok">✔ {{ LETTERS[lastRound.correct] }}. {{ lastRound.options[lastRound.correct] }}</strong>
        </p>
        <p class="flip" style="animation-delay: 1100ms">You picked: <strong>{{ lastRound.yours === null ? 'nothing' : LETTERS[lastRound.yours] }}</strong>
          {{ lastRound.yours === null ? '' : lastRound.yours === lastRound.correct ? '✔ Correct' : '✖ Not this time' }}</p>
        <p v-if="lastRound.disputed" class="mt-1"><StatusBadge kind="warn">The fact checker disagreed, so this round scores nothing for anyone.</StatusBadge></p>
        <p class="mt-3 rounded-xl bg-white/5 px-4 py-3 italic">🎤 Host: “{{ lastRound.host }}”</p>
      </div>

      <div v-if="game.status === 'finished'" class="card text-center relative overflow-hidden" role="status" style="border-color: var(--accent)">
        <div v-if="iWon" aria-hidden="true" class="pointer-events-none absolute inset-0">
          <span v-for="n in 14" :key="n" class="confetti absolute text-2xl" :style="{ left: `${n * 7}%`, animationDelay: `${(n % 5) * 400}ms` }">{{ ['🎉', '✨', '⭐'][n % 3] }}</span>
        </div>
        <p class="text-6xl" aria-hidden="true">{{ iWon ? '🏆' : '🤪' }}</p>
        <h2 class="font-display text-3xl font-extrabold text-accent">{{ iWon ? 'You are the champion!' : 'What a show! The AIs got lucky this time.' }}</h2>
        <p v-if="game.stopped" class="mt-1"><StatusBadge kind="warn">This game used its model budget and ended early, so it does not count on the leaderboard.</StatusBadge></p>
        <p class="mt-1">Winner{{ game.result!.winners.length > 1 ? 's' : '' }}: <strong>{{ game.result!.winners.map(scoreName).join(', ') }}</strong> with {{ game.result!.points }} points.</p>
        <ol class="flex justify-center items-end gap-3 mt-4" aria-label="Final podium">
          <li v-for="(row, index) in standings.slice(0, 3)" :key="row.id" class="glass px-4 flex flex-col items-center justify-end"
              :style="{ height: `${[7, 5.5, 4.5][index]}rem`, order: [2, 1, 3][index] }">
            <span aria-hidden="true">{{ MEDALS[index] }}</span><strong class="text-sm">{{ row.name }}</strong><span class="text-accent font-bold">{{ row.points }}</span>
          </li>
        </ol>
        <div class="flex flex-wrap justify-center gap-3 mt-4">
          <button class="btn btn-game" @click="leave">Play again</button>
          <NuxtLink to="/games/quiz/leaderboard" class="btn btn-quiet">Leaderboard</NuxtLink>
          <NuxtLink to="/" class="btn btn-quiet">Back to Arcadia</NuxtLink>
        </div>
      </div>
      <button v-else-if="!game.current" class="btn btn-game btn-lg self-start" :disabled="busy" @click="next">
        {{ busy ? 'The writer is thinking…' : game.round === 0 ? 'First question' : 'Next question' }}
      </button>
    </template>
  </section>
</template>

<style scoped>
/* Cards flip in one after another; confetti falls slowly (nothing flashes). */
.flip { animation: flip 400ms both; }
@keyframes flip { from { opacity: 0; transform: rotateX(80deg); } }
.confetti { top: -2rem; animation: fall 3.5s linear infinite; }
@keyframes fall { to { transform: translateY(26rem) rotate(200deg); } }
</style>
