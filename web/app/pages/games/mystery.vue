<script setup lang="ts">
import { speakerOf } from '~/utils/mystery'

const { story, game, problem, busy, talking, load, start, ask, act, leave } = useMystery()
const turn = reactive({ suspect: '', question: '', room: '', files: '', accuseSuspect: '', accuseWeapon: '' })
const playing = computed(() => game.value?.status === 'playing')

onMounted(load)

// Candles: one per question left. The most seen so far is the full row, so used questions show as candles gone out.
const most = ref(0)
watch(() => game.value?.questions_left, (left) => { most.value = Math.max(most.value, left ?? 0) }, { immediate: true })
const roomName = (id?: string) => story.value?.rooms.find(room => room.id === id)?.name ?? ''
const { avatar } = useAvatar()
// Who said each line, so the chat can show the right character next to it.
const speaker = (who: string) => speakerOf(who, story.value?.suspects ?? [])
// The suspect being questioned right now: their mouth moves while the answer appears.
const asking = ref('')
const asked = computed(() => story.value?.suspects.find(suspect => suspect.id === (asking.value || turn.suspect)))
const suspectName = (id: string) => story.value?.suspects.find(suspect => suspect.id === id)?.name ?? id
// Counts and marks from what the server sent: clues found per room, the last room searched, who has answered.
const cluesIn = (roomId: string) => game.value?.clues.filter(clue => clue.room === roomId).length ?? 0
const lastRoom = computed(() => game.value?.searched.at(-1))
const questioned = (name: string) => !!game.value?.history.some(line => line.who === name)

function chooseSuspect(id: string) {
  turn.suspect = id
  document.getElementById('question')?.focus()
}

async function sendQuestion() {
  asking.value = turn.suspect
  await ask(turn.suspect, turn.question)
  asking.value = ''
  if (!problem.value) turn.question = ''
}
async function sendFiles() {
  await act('files', { question: turn.files })
  if (!problem.value) turn.files = ''
}
</script>

<template>
  <section class="mt-2 flex flex-col gap-4" data-game="mystery">
    <header class="glass p-5 relative overflow-hidden">
      <div aria-hidden="true" class="absolute -right-6 -top-6 text-8xl opacity-20 float">🔍</div>
      <p class="font-display text-accent tracking-[0.25em] text-sm">MIDNIGHT MANSION</p>
      <h1 class="glow-title font-display text-3xl sm:text-4xl font-extrabold text-accent">{{ story?.title ?? 'Midnight Mansion' }}</h1>
      <p v-if="story" class="mt-2 max-w-3xl">{{ story.intro }}</p>
      <div v-if="game" class="mt-3 flex flex-wrap items-center gap-2">
        <span class="font-bold">Questions left: {{ game.questions_left }}</span>
        <span aria-hidden="true" class="text-2xl tracking-tight">
          <span v-for="n in most" :key="n" :class="n <= game.questions_left ? '' : 'opacity-25 grayscale'">🕯️</span>
        </span>
      </div>
    </header>

    <GameTutorial game="mystery" :steps="[
      { icon: '🗣️', text: 'Pick a suspect card and ask a question. Each question uses one candle.' },
      { icon: '🗺️', text: 'Search the rooms on the map. Clues you find are pinned on the evidence board.' },
      { icon: '☝️', text: 'When you are sure, accuse a suspect and the item they used. The game checks your answer.' },
    ]" />
    <ProblemBanner :problem="problem" />

    <div v-if="!game" class="glass p-8 text-center">
      <p class="text-lg mb-4">A cozy mystery: spooky, never gory. Question the suspects, search the rooms, then name who did it.</p>
      <button class="btn btn-game btn-lg" :disabled="busy || !story" @click="start">{{ busy ? 'Fog rolling in…' : 'Start a new case' }}</button>
    </div>

    <template v-else>
      <!-- The result is decided by the game's code; the page only shows it. -->
      <div v-if="!playing" class="card text-center" role="status" style="border-color: var(--accent)">
        <p class="text-6xl" aria-hidden="true">{{ game.status === 'won' ? '🎉' : '🕯️' }}</p>
        <h2 class="font-display text-3xl font-extrabold text-accent">{{ game.status === 'won' ? 'Case solved!' : 'The culprit slipped away into the fog.' }}</h2>
        <p v-if="game.report" class="mt-1">Points: <strong>{{ game.report.points }}</strong> · Questions used: <strong>{{ game.report.effort }}</strong></p>
        <div class="flex flex-wrap justify-center gap-3 mt-4">
          <button class="btn btn-game" @click="leave(); start()">Play again</button>
          <NuxtLink to="/games/mystery/leaderboard" class="btn btn-quiet">Leaderboard</NuxtLink>
          <NuxtLink to="/" class="btn btn-quiet">Back to Arcadia</NuxtLink>
        </div>
      </div>

      <div v-if="game.pending" class="card" role="alertdialog" aria-labelledby="sure" style="border-color: var(--color-magenta); box-shadow: 0 0 30px rgb(232 121 249 / 0.4)">
        <p class="text-4xl" aria-hidden="true">⚖️</p>
        <h2 id="sure" class="font-display font-bold text-2xl">You accuse {{ suspectName(game.pending.suspect) }} with the {{ game.pending.weapon }}.</h2>
        <p class="text-lg">{{ game.pending.question }}</p>
        <div class="flex flex-wrap gap-3 mt-3">
          <button class="btn btn-danger" :disabled="busy" @click="act('confirm', { sure: true })">Yes, I am sure</button>
          <button class="btn btn-quiet" :disabled="busy" @click="act('confirm', { sure: false })">No, keep looking</button>
        </div>
      </div>

      <!-- Suspect cards: pick one to question. -->
      <div>
        <h2 class="font-display text-2xl font-bold mb-2">Suspects</h2>
        <ul class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <li v-for="suspect in story?.suspects" :key="suspect.id">
            <button class="card card-pick w-full h-full text-left flex flex-col gap-1" :aria-pressed="turn.suspect === suspect.id"
                    :aria-selected="turn.suspect === suspect.id" :disabled="!playing || !!game.pending" @click="chooseSuspect(suspect.id)">
              <span class="flex items-center gap-2">
                <span class="portrait shrink-0 rounded-2xl flex items-end justify-center w-16 h-20 overflow-hidden">
                  <SuspectFigure :id="suspect.id" :talk="!!talking && asking === suspect.id" :size="56" />
                </span>
                <span><strong class="text-lg">{{ suspect.name }}</strong><br><span class="hint">{{ suspect.role }}</span></span>
              </span>
              <span class="text-sm">“{{ suspect.alibi }}”</span>
              <span v-if="suspect.voice" class="hint italic">Speaks: {{ suspect.voice }}</span>
              <span class="flex flex-wrap gap-2 text-sm mt-1">
                <span v-if="questioned(suspect.name)" class="badge text-cyan">💬 Questioned</span>
                <span v-if="turn.suspect === suspect.id" class="badge text-accent">✔ Selected · ask below</span>
                <span v-else-if="playing && !game.pending" class="underline">Interrogate</span>
              </span>
            </button>
          </li>
        </ul>
      </div>

      <div class="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <div class="glass p-0 flex flex-col overflow-hidden">
          <!-- The interrogation room: you face the suspect under a swinging lamp. -->
          <div class="interrogation relative flex items-end justify-between px-6 pt-8 pb-2" aria-hidden="true">
            <span class="lamp" />
            <div class="flex flex-col items-center"><AvatarFigure :avatar="avatar" :size="58" /><span class="text-xs font-bold text-cyan">YOU</span></div>
            <p class="self-center font-display text-lg font-bold text-center px-2">{{ asked ? (talking && asking ? `${asked.name} is answering…` : `Questioning ${asked.name}`) : 'Pick a suspect to question' }}</p>
            <div class="flex flex-col items-center scale-x-[-1]"><SuspectFigure v-if="asked" :id="asked.id" :talk="!!talking" :size="58" /><span v-else class="text-5xl scale-x-[-1]">❔</span></div>
          </div>
          <div class="chat flex flex-col gap-3 p-4 max-h-[26rem] overflow-y-auto" aria-live="polite">
            <h2 class="font-display text-2xl font-bold">📜 Case notes</h2>
            <p v-if="!game.history.length" class="hint">Nothing yet. Ask a suspect a question to begin.</p>
            <template v-for="(line, index) in game.history" :key="index">
              <p v-if="speaker(line.who) === 'narrator'" class="say narrator">🕯️ {{ line.text }}</p>
              <p v-else-if="speaker(line.who) === 'clue'" class="say clue">🔍 <strong>Clue:</strong> {{ line.text }}</p>
              <div v-else class="say-row" :class="{ mine: speaker(line.who) === 'detective' }">
                <span class="face" aria-hidden="true">
                  <AvatarFigure v-if="speaker(line.who) === 'detective'" :avatar="avatar" :size="34" />
                  <span v-else-if="speaker(line.who) === 'files'" class="text-3xl">📓</span>
                  <SuspectFigure v-else :id="speaker(line.who)" :size="34" />
                </span>
                <p class="say bubble"><strong :class="speaker(line.who) === 'detective' ? 'text-cyan' : 'text-accent'">{{ speaker(line.who) === 'detective' ? 'You' : line.who }}</strong><br>{{ line.text }}</p>
              </div>
            </template>
            <div v-if="talking" class="say-row">
              <span class="face" aria-hidden="true"><SuspectFigure v-if="asking" :id="asking" :talk="true" :size="34" /></span>
              <p class="say bubble"><strong class="text-accent">{{ asked?.name ?? '…' }}</strong><br>{{ talking }}<span class="animate-pulse">▌</span></p>
            </div>
          </div>
        </div>

        <!-- Evidence board: found clues pinned with red string, each with the room it came from. -->
        <aside class="glass p-5" style="background-image: radial-gradient(rgb(161 98 7 / 0.12) 1px, transparent 1px); background-size: 14px 14px">
          <h2 class="font-display text-2xl font-bold mb-3">📌 Evidence board</h2>
          <p v-if="!game.clues.length" class="hint">No clues yet. Search the rooms on the map below.</p>
          <ul class="flex flex-col gap-3">
            <li v-for="(clue, index) in game.clues" :key="clue.id" class="relative bg-amber-50 text-night rounded-md p-3 shadow-lg"
                :style="{ transform: `rotate(${index % 2 ? 1.5 : -1.5}deg)` }">
              <span aria-hidden="true" class="absolute -top-2 left-1/2 w-4 h-4 rounded-full bg-red-600 shadow" />
              <span v-if="clue.room" class="block text-xs font-bold uppercase tracking-wide text-red-800">Found in: {{ roomName(clue.room) || clue.room }}</span>
              {{ clue.text }}
            </li>
          </ul>
        </aside>
      </div>

      <!-- The mansion map: rooms stay in fog until searched. Clicking a room searches it. -->
      <div class="glass p-5">
        <h2 class="font-display text-2xl font-bold mb-3">🗺️ Mansion map</h2>
        <MansionMap :rooms="story?.rooms ?? []" :searched="game.searched" :here="lastRoom" :clues="cluesIn"
                    :locked="busy || !playing || !!game.pending" @search="room => act('search', { room })" />
        <p class="hint mt-2 text-center">Click a room in the fog to search it. 📍 shows where you searched last.</p>
      </div>

      <div v-if="playing && !game.pending" class="grid gap-4 md:grid-cols-2">
        <form class="glass p-5 flex flex-col gap-2" @submit.prevent="sendQuestion">
          <h2 class="font-display text-xl font-bold">🗣️ Question a suspect</h2>
          <select v-model="turn.suspect" class="field" required aria-label="Suspect">
            <option value="" disabled>Choose a suspect</option>
            <option v-for="suspect in story?.suspects" :key="suspect.id" :value="suspect.id">{{ suspect.name }}</option>
          </select>
          <input id="question" v-model="turn.question" class="field" required maxlength="300" placeholder="Where were you at midnight?" aria-label="Question">
          <p class="hint">{{ turn.question.length }} / 300 characters</p>
          <button class="btn btn-game" :disabled="busy || game.questions_left < 1">Ask</button>
        </form>

        <form class="glass p-5 flex flex-col gap-2" @submit.prevent="sendFiles">
          <h2 class="font-display text-xl font-bold">📓 Read the case files</h2>
          <input v-model="turn.files" class="field" required maxlength="300" placeholder="What do the files say about the pearl?" aria-label="Case files question">
          <p class="hint">Uses one question. The answer appears in the case notes.</p>
          <button class="btn btn-quiet" :disabled="busy || game.questions_left < 1">Look it up</button>
        </form>

        <form class="glass p-5 flex flex-col gap-2 md:col-span-2" @submit.prevent="act('accuse', { suspect: turn.accuseSuspect, weapon: turn.accuseWeapon })">
          <h2 class="font-display text-xl font-bold">☝️ Make an accusation</h2>
          <div class="grid gap-2 sm:grid-cols-2">
            <select v-model="turn.accuseSuspect" class="field" required aria-label="Accused suspect">
              <option value="" disabled>Who did it?</option>
              <option v-for="suspect in story?.suspects" :key="suspect.id" :value="suspect.id">{{ suspect.name }}</option>
            </select>
            <select v-model="turn.accuseWeapon" class="field" required aria-label="Item used">
              <option value="" disabled>With what?</option>
              <option v-for="weapon in story?.weapons" :key="weapon.id" :value="weapon.id">{{ weapon.name }}</option>
            </select>
          </div>
          <button class="btn btn-danger self-start" :disabled="busy">Accuse</button>
        </form>
      </div>
    </template>
  </section>
</template>

<style scoped>
.portrait { background: radial-gradient(circle at 50% 30%, color-mix(in srgb, var(--accent) 35%, transparent), rgb(255 255 255 / 0.04)); }
/* The interrogation room: a dark wall, a lamp swinging over the table. */
.interrogation { background: linear-gradient(#1a1033, #0d0a1f); border-bottom: 3px solid #3f2a1d; }
.lamp { position: absolute; left: 50%; top: 0; width: 2px; height: 1.6rem; background: #64748b; transform-origin: top; animation: lamp 3s ease-in-out infinite; }
.lamp::after { content: ''; position: absolute; left: -14px; top: 1.5rem; width: 30px; height: 14px; border-radius: 15px 15px 0 0; background: #facc15;
  box-shadow: 0 10px 60px 20px rgb(250 204 21 / 0.25); }
@keyframes lamp { 0%, 100% { transform: rotate(10deg); } 50% { transform: rotate(-10deg); } }
/* Chat bubbles pop in; yours on the right, the others on the left. */
.say { animation: say-in 350ms cubic-bezier(.2, 1.4, .5, 1) both; }
@keyframes say-in { from { opacity: 0; transform: translateY(10px) scale(0.92); } }
.say-row { display: flex; align-items: flex-end; gap: 0.5rem; max-width: 92%; }
.say-row.mine { flex-direction: row-reverse; align-self: flex-end; }
.face { flex-shrink: 0; width: 2.4rem; display: flex; justify-content: center; }
.bubble { position: relative; border-radius: 1.1rem 1.1rem 1.1rem 0.3rem; padding: 0.55rem 0.85rem; background: rgb(255 255 255 / 0.07); border: 1px solid rgb(255 255 255 / 0.1); }
.mine .bubble { border-radius: 1.1rem 1.1rem 0.3rem 1.1rem; background: rgb(34 211 238 / 0.12); border-color: rgb(34 211 238 / 0.35); }
.narrator { align-self: center; text-align: center; font-style: italic; color: rgb(255 255 255 / 0.75); max-width: 90%; }
.clue { align-self: center; background: #fffbeb; color: #0b1026; border-radius: 6px; padding: 0.4rem 0.8rem; transform: rotate(-1deg); box-shadow: 0 4px 10px rgb(0 0 0 / 0.3); }
</style>
