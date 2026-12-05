<script setup lang="ts">
import { ANSWERS, COLOURS, GAME_THEME, STATUS, TEXT_ON_NIGHT, WHITE_TEXT_ON, contrast, type ColourName, type StatusKind } from '~/utils/theme'

// Every piece of the design system on one page, to check how it looks. It shows no player data
// and calls no API, so it is open without signing in.
const colourNames = Object.keys(COLOURS) as ColourName[]
const statusKinds = Object.keys(STATUS) as StatusKind[]
const picked = ref<string[]>(['eggs'])
function toggle(item: string) {
  picked.value = picked.value.includes(item) ? picked.value.filter(x => x !== item) : [...picked.value, item]
}
// How each colour is used, with its readability (WCAG contrast): as words on the background, or behind white words.
function use(name: ColourName) {
  if (TEXT_ON_NIGHT.includes(name)) return `text · ${contrast(COLOURS[name], COLOURS.night).toFixed(1)}:1`
  if (WHITE_TEXT_ON.includes(name)) return `white text on it · ${contrast('#ffffff', COLOURS[name]).toFixed(1)}:1`
  return 'background'
}
</script>

<template>
  <section class="flex flex-col gap-8 py-6">
    <header class="text-center">
      <h1 class="glow-title text-cyan text-4xl sm:text-5xl font-extrabold">Arcadia style guide</h1>
      <p class="hint mt-2">The colours, type and pieces every screen is built from (app/assets/css/main.css, app/utils/theme.ts).</p>
    </header>

    <div class="glass p-5">
      <h2 class="text-2xl font-bold mb-3">Colours</h2>
      <ul class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
        <li v-for="name in colourNames" :key="name" class="flex items-center gap-2">
          <span class="w-10 h-10 rounded-lg border border-white/20 shrink-0" :style="{ background: COLOURS[name] }" />
          <span class="text-sm leading-tight"><strong>{{ name }}</strong><br>{{ COLOURS[name] }}<br>{{ use(name) }}</span>
        </li>
      </ul>
      <p class="hint mt-3">The number is how readable the words are (4.5:1 or more passes WCAG AA; tests/theme.test.ts checks every one).</p>
    </div>

    <div class="glass p-5">
      <h2 class="text-2xl font-bold mb-3">Type</h2>
      <p class="font-display text-4xl sm:text-5xl font-extrabold">Baloo 2 for titles</p>
      <p class="font-display text-2xl font-bold">Enter the World of Intelligence</p>
      <p class="mt-2">Inter for reading. Body text is 17px, so it is easy to read at any age. <strong>Bold</strong> for what matters.</p>
      <p class="hint">Hints and small print are a little lighter, never too small.</p>
    </div>

    <div class="glass p-5">
      <h2 class="text-2xl font-bold mb-3">Buttons</h2>
      <div class="flex flex-wrap gap-3 items-center">
        <button class="btn">Main action</button>
        <button class="btn btn-quiet">Quiet</button>
        <button class="btn btn-danger">Delete account</button>
        <button class="btn" disabled>Disabled</button>
        <button class="btn btn-lg">ENTER ARCADE</button>
      </div>
      <div class="flex flex-wrap gap-3 mt-3">
        <button v-for="(theme, game) in GAME_THEME" :key="game" class="btn btn-game" :data-game="game">
          <span aria-hidden="true">{{ theme.icon }}</span> ENTER {{ game.toUpperCase() }}
        </button>
      </div>
      <p class="hint mt-3">Every button is at least 44px tall. Press Tab to see the focus ring.</p>
    </div>

    <div class="grid gap-4 md:grid-cols-3">
      <article v-for="(theme, game) in GAME_THEME" :key="game" class="card card-pick" :data-game="game" tabindex="0">
        <p class="text-4xl" aria-hidden="true">{{ theme.icon }}</p>
        <h3 class="text-2xl font-bold text-accent capitalize">{{ game }} card</h3>
        <p>Each game has its own accent colour. Hover or focus to see the glow.</p>
        <hr class="neon-line my-3">
      </article>
    </div>

    <div class="glass p-5">
      <h2 class="text-2xl font-bold mb-3">Form fields and chips</h2>
      <div class="grid gap-4 md:grid-cols-2">
        <div>
          <label class="label" for="sg-name">Username</label>
          <input id="sg-name" class="field" placeholder="neon_fox">
          <p class="hint mt-1">3 to 20 letters, numbers or _</p>
        </div>
        <div>
          <label class="label" for="sg-bad">Email</label>
          <input id="sg-bad" class="field" aria-invalid="true" value="not-an-email">
          <p class="text-danger mt-1">✖ That does not look like an email.</p>
        </div>
      </div>
      <div class="flex flex-wrap gap-2 mt-4" data-game="kitchen">
        <button v-for="item in ['eggs', 'rice', 'spinach', 'cheese']" :key="item" class="chip"
                :aria-pressed="picked.includes(item)" @click="toggle(item)">{{ item }}</button>
      </div>
    </div>

    <div class="glass p-5">
      <h2 class="text-2xl font-bold mb-3">Status: colour, icon and word together</h2>
      <div class="flex flex-wrap gap-3">
        <StatusBadge v-for="kind in statusKinds" :key="kind" :kind="kind" />
        <StatusBadge kind="danger">Allergy problem</StatusBadge>
      </div>
      <ProblemBanner :problem="{ status: 503, code: 'game_down', message: 'This game is not running right now. Try again in a minute.', retryAfter: null }" />
    </div>

    <div class="glass p-5" data-game="quiz">
      <h2 class="text-2xl font-bold mb-3">Quiz answers: colour, shape and letter</h2>
      <div class="grid gap-3 sm:grid-cols-2">
        <button v-for="answer in ANSWERS" :key="answer.letter" class="btn"
                :style="{ background: COLOURS[answer.colour] }">
          <AnswerShape :shape="answer.shape" /> <span>{{ answer.letter }}. An answer</span>
        </button>
      </div>
    </div>

    <div class="glass p-5">
      <h2 class="text-2xl font-bold mb-3">Loading</h2>
      <div class="flex flex-col gap-2" aria-hidden="true">
        <div class="skeleton h-6 w-2/3" />
        <div class="skeleton h-6 w-1/2" />
      </div>
      <p class="hint mt-2">Motion stops when the computer asks for less motion, or when Motion is off in Settings.</p>
    </div>
  </section>
</template>
