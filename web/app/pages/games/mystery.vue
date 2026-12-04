<script setup lang="ts">
const { story, game, problem, busy, talking, load, start, ask, act, leave } = useMystery()
const turn = reactive({ suspect: '', question: '', room: '', files: '', accuseSuspect: '', accuseWeapon: '' })
const playing = computed(() => game.value?.status === 'playing')

onMounted(load)

async function sendQuestion() {
  await ask(turn.suspect, turn.question)
  if (!problem.value) turn.question = ''
}
async function sendFiles() {
  await act('files', { question: turn.files })
  if (!problem.value) turn.files = ''
}
</script>

<template>
  <section class="mt-4 flex flex-col gap-4">
    <header class="glass p-5">
      <h1 class="font-display text-3xl font-bold text-mansion">{{ story?.title ?? 'Midnight Mansion' }}</h1>
      <p v-if="story" class="text-white/80 mt-2">{{ story.intro }}</p>
      <p v-if="game" class="mt-2">🕯️ Questions left: <strong>{{ game.questions_left }}</strong></p>
    </header>

    <ProblemBanner :problem="problem" />

    <div v-if="!game" class="glass p-5">
      <button class="btn" :disabled="busy || !story" @click="start">Start a new case</button>
    </div>

    <template v-else>
      <!-- The result is decided by the game's code; the page only shows it. -->
      <div v-if="!playing" class="glass p-5" role="status">
        <h2 class="font-display text-2xl font-bold">{{ game.status === 'won' ? '🎉 Case solved!' : '💀 The thief got away.' }}</h2>
        <p v-if="game.report">Points: {{ game.report.points }} · Questions used: {{ game.report.effort }}</p>
        <div class="flex gap-3 mt-3">
          <button class="btn" @click="leave(); start()">Play again</button>
          <NuxtLink to="/games/mystery/leaderboard" class="btn btn-quiet">Leaderboard</NuxtLink>
        </div>
      </div>

      <div v-if="game.pending" class="glass p-5 border-magenta" role="alertdialog" aria-labelledby="sure">
        <h2 id="sure" class="font-bold text-xl">You accuse {{ game.pending.suspect }} with the {{ game.pending.weapon }}. {{ game.pending.question }}</h2>
        <div class="flex gap-3 mt-3">
          <button class="btn" :disabled="busy" @click="act('confirm', { sure: true })">Yes, I am sure</button>
          <button class="btn btn-quiet" :disabled="busy" @click="act('confirm', { sure: false })">No, keep looking</button>
        </div>
      </div>

      <div class="grid gap-4 md:grid-cols-[2fr_1fr]">
        <div class="glass p-5 flex flex-col gap-2 max-h-[32rem] overflow-y-auto" aria-live="polite">
          <h2 class="font-bold">Case notes</h2>
          <p v-for="(line, index) in game.history" :key="index"><strong :class="line.who === 'Detective' ? 'text-cyan' : 'text-mansion'">{{ line.who }}:</strong> {{ line.text }}</p>
          <p v-if="talking" class="opacity-80"><strong class="text-mansion">…</strong> {{ talking }}</p>
        </div>
        <aside class="glass p-5">
          <h2 class="font-bold mb-2">Suspects</h2>
          <ul class="text-sm flex flex-col gap-2">
            <li v-for="suspect in story?.suspects" :key="suspect.id"><strong>{{ suspect.name }}</strong>, {{ suspect.role }}<br><span class="text-white/60">{{ suspect.alibi }}</span></li>
          </ul>
          <h2 class="font-bold mt-4 mb-2">Clues found</h2>
          <ul class="text-sm list-disc pl-4">
            <li v-for="clue in game.clues" :key="clue.id">{{ clue.text }}</li>
            <li v-if="!game.clues.length" class="list-none -ml-4 text-white/60">None yet. Search the rooms.</li>
          </ul>
        </aside>
      </div>

      <div v-if="playing && !game.pending" class="grid gap-4 md:grid-cols-2">
        <form class="glass p-5 flex flex-col gap-2" @submit.prevent="sendQuestion">
          <h2 class="font-bold">Question a suspect</h2>
          <select v-model="turn.suspect" class="field" required aria-label="Suspect">
            <option value="" disabled>Choose a suspect</option>
            <option v-for="suspect in story?.suspects" :key="suspect.id" :value="suspect.id">{{ suspect.name }}</option>
          </select>
          <input v-model="turn.question" class="field" required maxlength="300" placeholder="Where were you at midnight?" aria-label="Question">
          <button class="btn" :disabled="busy || game.questions_left < 1">Ask</button>
        </form>

        <form class="glass p-5 flex flex-col gap-2" @submit.prevent="act('search', { room: turn.room })">
          <h2 class="font-bold">Search a room</h2>
          <select v-model="turn.room" class="field" required aria-label="Room">
            <option value="" disabled>Choose a room</option>
            <option v-for="room in story?.rooms" :key="room.id" :value="room.id">{{ room.name }}{{ game.searched.includes(room.id) ? ' (searched)' : '' }}</option>
          </select>
          <button class="btn" :disabled="busy">Search</button>
        </form>

        <form class="glass p-5 flex flex-col gap-2" @submit.prevent="sendFiles">
          <h2 class="font-bold">Read the case files</h2>
          <input v-model="turn.files" class="field" required maxlength="300" placeholder="What do the files say about the pearl?" aria-label="Case files question">
          <button class="btn" :disabled="busy || game.questions_left < 1">Look it up</button>
        </form>

        <form class="glass p-5 flex flex-col gap-2" @submit.prevent="act('accuse', { suspect: turn.accuseSuspect, weapon: turn.accuseWeapon })">
          <h2 class="font-bold">Make an accusation</h2>
          <select v-model="turn.accuseSuspect" class="field" required aria-label="Accused suspect">
            <option value="" disabled>Who did it?</option>
            <option v-for="suspect in story?.suspects" :key="suspect.id" :value="suspect.id">{{ suspect.name }}</option>
          </select>
          <select v-model="turn.accuseWeapon" class="field" required aria-label="Item used">
            <option value="" disabled>With what?</option>
            <option v-for="weapon in story?.weapons" :key="weapon.id" :value="weapon.id">{{ weapon.name }}</option>
          </select>
          <button class="btn" :disabled="busy">Accuse</button>
        </form>
      </div>
    </template>
  </section>
</template>
