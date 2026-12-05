<script setup lang="ts">
import { ANSWERS, COLOURS } from '~/utils/theme'
import { moodFor, places, podium } from '~/utils/quiz'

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

// The scores, highest first, ties sharing a place (display order only; the winners come from the server).
const standings = computed(() => places(game.value?.scores ?? {}).map(row => ({ ...row, name: scoreName(row.id) })))
const steps = computed(() => podium(standings.value))
const iWon = computed(() => !!game.value?.result?.winners.some(id => !game.value?.names[id]))
const MEDALS: Record<number, string> = { 1: '🥇', 2: '🥈', 3: '🥉' }
const CAST = ['rookie', 'professor', 'joker'] // the IDs the server uses for the three AI contestants
const isAI = (id: string) => CAST.includes(id)

// How each character reacts after a round: cheers if their pick was right, droops if wrong.
function moodOf(id: string) {
  const round = lastRound.value
  if (!round || game.value?.current) return 'idle'
  const choice = isAI(id) ? round.picks.find(item => item.id === id)?.choice ?? null : round.yours
  return moodFor(choice, round.correct, round.disputed)
}

// The big "Correct!" or "Not this time" pop-up for your own pick, shown for a moment after each round.
const flash = ref<'right' | 'wrong' | null>(null)
let flashTimer: ReturnType<typeof setTimeout> | undefined
watch(() => lastRound.value?.round, (round, before) => {
  const last = lastRound.value
  if (!round || round === before || !last || last.yours === null || last.disputed) return
  flash.value = last.yours === last.correct ? 'right' : 'wrong'
  play(flash.value === 'right' ? 'chime' : 'buzz')
  clearTimeout(flashTimer)
  flashTimer = setTimeout(() => { flash.value = null }, 2600)
})
onBeforeUnmount(() => clearTimeout(flashTimer))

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
        <div v-for="role in CAST" :key="role" class="card flex flex-col items-center">
          <ContestantFigure :id="role" :size="72" /><p class="font-bold capitalize">The {{ role }}</p><p class="hint text-sm">{{ PERSONALITY[role] }}</p>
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
        <li v-for="row in standings" :key="row.id" class="card text-center py-3 flex flex-col items-center" :style="row.name === 'You' ? 'border-color: var(--color-cyan)' : ''">
          <ContestantFigure :id="row.id" :mood="moodOf(row.id)" :size="56" />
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
      <div v-if="lastRound && !game.current" class="glass p-5 relative overflow-hidden" aria-live="polite">
        <!-- Your own result for a moment: a burst of stars when right, a gentle shake when wrong. -->
        <div v-if="flash" :key="lastRound.round" class="pop absolute inset-0 z-10 flex items-center justify-center pointer-events-none" aria-hidden="true">
          <template v-if="flash === 'right'">
            <span v-for="n in 12" :key="n" class="burst absolute text-2xl" :style="{ '--angle': `${n * 30}deg` }">{{ ['⭐', '✨', '🎉'][n % 3] }}</span>
          </template>
          <p class="font-display text-5xl sm:text-6xl font-extrabold glow-title" :class="flash === 'right' ? 'text-ok pop-in' : 'text-danger shake'">
            {{ flash === 'right' ? 'Correct!' : 'Not this time' }}
          </p>
        </div>
        <h2 class="font-display text-xl font-bold">Round {{ lastRound.round }}: {{ lastRound.question }}</h2>
        <ul class="grid gap-2 sm:grid-cols-3 mt-3">
          <li v-for="(choice, index) in lastRound.picks" :key="choice.id" class="card flip text-sm flex gap-3 items-start" :style="{ animationDelay: `${index * 350}ms` }">
            <ContestantFigure :id="choice.id" :mood="moodFor(choice.choice, lastRound.correct, lastRound.disputed)" :size="40" />
            <span><strong>{{ choice.name }}</strong> chose
            <strong>{{ LETTERS[choice.choice] }}</strong> {{ choice.choice === lastRound.correct ? '✔' : '✖' }}<br>
            <span class="hint">{{ choice.reason }}</span></span>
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
        <p v-if="iWon" class="text-6xl pop-in" aria-hidden="true">🏆</p>
        <h2 class="font-display text-3xl font-extrabold text-accent">{{ iWon ? 'You are the champion!' : 'What a show! The AIs got lucky this time.' }}</h2>
        <p v-if="game.stopped" class="mt-1"><StatusBadge kind="warn">This game used its model budget and ended early, so it does not count on the leaderboard.</StatusBadge></p>
        <p class="mt-1">Winner{{ game.result!.winners.length > 1 ? 's' : '' }}: <strong>{{ game.result!.winners.map(scoreName).join(', ') }}</strong> with {{ game.result!.points }} points.</p>

        <!-- The podium: 2nd, 1st, 3rd. Steps rise one by one, then the characters hop on; ties share a step. -->
        <ol class="stage relative mx-auto mt-6 flex justify-center items-end gap-2 sm:gap-3 max-w-2xl" aria-label="Final podium">
          <li v-for="step in steps" :key="step.place" class="flex-1 min-w-0 flex flex-col items-center" :aria-label="`Place ${step.place}: ${step.rows.map(row => `${row.name}, ${row.points} points`).join('; ')}`">
            <div class="flex justify-center items-end gap-1 px-1">
              <div v-for="(row, index) in step.rows" :key="row.id" class="hop flex flex-col items-center" :style="{ animationDelay: `${{ 3: 300, 2: 700, 1: 1100 }[step.place]! + 200 + index * 150}ms` }">
                <ContestantFigure :id="row.id" :mood="step.place === 1 ? 'happy' : 'idle'" :size="step.rows.length > 2 ? 46 : 58" />
                <strong class="text-xs sm:text-sm leading-tight text-center max-w-[7rem] min-h-[2.5em] flex items-end justify-center">{{ row.name }}</strong>
              </div>
            </div>
            <div class="step w-full mt-1 rounded-t-xl flex flex-col items-center justify-start pt-2" :class="`step-${step.place}`"
                 :style="{ height: `${{ 1: 9, 2: 7, 3: 5.5 }[step.place]}rem`, animationDelay: `${{ 3: 300, 2: 700, 1: 1100 }[step.place]}ms` }">
              <span class="font-display text-3xl font-extrabold leading-none"><span aria-hidden="true">{{ MEDALS[step.place] }}</span> {{ step.place }}</span>
              <span class="font-bold text-sm mt-1">{{ step.rows[0]!.points }} pts</span>
            </div>
          </li>
        </ol>
        <p v-if="standings.some(row => row.place > 3)" class="hint mt-2">
          Also played: <span v-for="row in standings.filter(item => item.place > 3)" :key="row.id">{{ row.name }} ({{ row.points }}) </span>
        </p>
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
/* Cards flip in one after another; confetti falls slowly (nothing flashes). Motion off stops all of it (main.css). */
.flip { animation: flip 400ms both; }
@keyframes flip { from { opacity: 0; transform: rotateX(80deg); } }
.confetti { top: -2rem; animation: fall 3.5s linear infinite; }
@keyframes fall { to { transform: translateY(26rem) rotate(200deg); } }

/* Your result pop-up: "Correct!" pops in with stars flying out; "Not this time" shakes gently; then it fades. */
.pop { background: radial-gradient(circle, rgb(7 11 31 / 0.85), rgb(7 11 31 / 0.55) 60%, transparent); animation: fade-away 2.6s both; }
.pop-in { animation: pop-in 600ms cubic-bezier(.2, 1.6, .4, 1) both; }
.shake { animation: shake 500ms ease-in-out both; }
.burst { animation: burst 1.2s ease-out both; }
@keyframes fade-away { 0%, 75% { opacity: 1; } 100% { opacity: 0; } }
@keyframes pop-in { from { transform: scale(0.2); opacity: 0; } }
@keyframes shake { 20%, 60% { transform: translateX(-10px); } 40%, 80% { transform: translateX(10px); } }
@keyframes burst { from { transform: rotate(var(--angle)) translateY(0) scale(0.4); opacity: 1; }
                   to { transform: rotate(var(--angle)) translateY(-9rem) scale(1.2); opacity: 0; } }

/* The podium: spotlights from above, steps rising from the floor, characters hopping on. */
.stage::before {
  content: ''; position: absolute; inset: -1.5rem 10% 0; pointer-events: none;
  background: conic-gradient(from 160deg at 50% -10%, transparent 0deg, rgb(250 204 21 / 0.18) 20deg, transparent 40deg);
}
.step { transform-origin: bottom; animation: rise 600ms cubic-bezier(.2, 1.3, .5, 1) both; color: #0b1026; }
.step-1 { background: linear-gradient(#fde047, #eab308); box-shadow: 0 0 30px rgb(250 204 21 / 0.45); }
.step-2 { background: linear-gradient(#e2e8f0, #94a3b8); }
.step-3 { background: linear-gradient(#fdba74, #f97316); }
.hop { animation: hop 500ms cubic-bezier(.3, 1.6, .5, 1) both; }
@keyframes rise { from { transform: scaleY(0); } }
@keyframes hop { from { opacity: 0; transform: translateY(-3rem); } }
</style>
