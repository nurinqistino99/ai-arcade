<script setup lang="ts">
const { topics, game, problem, busy, left, load, start, next, answer, finish, leave } = useQuiz()
const topic = ref('')
const LETTERS = ['A', 'B', 'C', 'D']
const lastRound = computed(() => game.value?.rounds.at(-1) ?? null)
// The scores use your Game ID as your name; anything that is not a contestant is you.
const scoreName = (id: string) => (game.value?.names[id] ? game.value.names[id] : 'You')

onMounted(load)
</script>

<template>
  <section class="mt-4 flex flex-col gap-4">
    <header class="glass p-5">
      <h1 class="font-display text-3xl font-bold text-quiz">Quiz Showdown</h1>
      <p v-if="game" class="mt-1">Topic: <strong>{{ game.topic }}</strong> · Round {{ game.round }} of {{ game.rounds_total }}</p>
    </header>

    <ProblemBanner :problem="problem" />

    <form v-if="!game" class="glass p-5 flex flex-col gap-3" @submit.prevent="start(topic)">
      <fieldset>
        <legend class="mb-2">Choose a topic</legend>
        <div class="flex flex-wrap gap-2">
          <label v-for="name in topics" :key="name" class="btn btn-quiet cursor-pointer" :class="{ 'ring-2 ring-cyan': topic === name }">
            <input v-model="topic" type="radio" name="topic" :value="name" class="sr-only"> {{ name }}
          </label>
        </div>
      </fieldset>
      <button class="btn" :disabled="busy || !topic">Start the quiz</button>
    </form>

    <template v-else>
      <div class="glass p-5">
        <h2 class="font-bold mb-2">Scores</h2>
        <ul class="flex flex-wrap gap-4">
          <li v-for="(points, id) in game.scores" :key="id">{{ scoreName(String(id)) }}: <strong>{{ points }}</strong></li>
        </ul>
      </div>

      <div v-if="game.current" class="glass p-5">
        <p class="text-2xl font-bold mb-1" aria-live="off">⏱️ {{ left }}s</p>
        <h2 class="text-xl font-bold mb-3">{{ game.current.question }}</h2>
        <div class="grid gap-2 md:grid-cols-2">
          <button v-for="(option, index) in game.current.options" :key="index" class="btn btn-quiet text-left"
                  :disabled="busy || game.answered || left === 0" @click="answer(index)">
            {{ LETTERS[index] }}) {{ option }}
          </button>
        </div>
        <p v-if="game.answered || left === 0" class="mt-3 text-white/70">Waiting for the round to close…</p>
      </div>

      <div v-if="lastRound && !game.current" class="glass p-5" aria-live="polite">
        <h2 class="font-bold">Round {{ lastRound.round }}: {{ lastRound.question }}</h2>
        <p class="mt-1">Answer: <strong>{{ LETTERS[lastRound.correct] }}) {{ lastRound.options[lastRound.correct] }}</strong></p>
        <p v-if="lastRound.disputed" class="text-yellow-300">The fact checker disagreed, so this round scores nothing for anyone.</p>
        <p>You picked: {{ lastRound.yours === null ? 'nothing' : LETTERS[lastRound.yours] }}</p>
        <ul class="mt-2 text-sm">
          <li v-for="pick in lastRound.picks" :key="pick.id"><strong>{{ pick.name }}</strong> chose {{ LETTERS[pick.choice] }}: {{ pick.reason }}</li>
        </ul>
        <p class="mt-2 italic">🎤 {{ lastRound.host }}</p>
      </div>

      <div v-if="game.status === 'finished'" class="glass p-5" role="status">
        <h2 class="font-display text-2xl font-bold">Game over!</h2>
        <p v-if="game.stopped" class="text-yellow-300">This game used its model budget and ended early, so it does not count on the leaderboard.</p>
        <p>Winner{{ game.result!.winners.length > 1 ? 's' : '' }}: {{ game.result!.winners.map(scoreName).join(', ') }} with {{ game.result!.points }} points.</p>
        <div class="flex gap-3 mt-3">
          <button class="btn" @click="leave">Play again</button>
          <NuxtLink to="/games/quiz/leaderboard" class="btn btn-quiet">Leaderboard</NuxtLink>
        </div>
      </div>
      <button v-else-if="!game.current" class="btn self-start" :disabled="busy" @click="next">
        {{ busy ? 'The writer is thinking…' : game.round === 0 ? 'First question' : 'Next question' }}
      </button>
    </template>
  </section>
</template>
