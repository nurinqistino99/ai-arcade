<script setup lang="ts">
import { STATIONS, attemptText, lastLineFor, stationOf } from '~/utils/kitchen'

const { allergens, order, problem, busy, load, place, newOrder } = useKitchen()
const form = reactive({ fridge: '', allergies: [] as string[], servings: 2 })
const dish = computed(() => order.value?.dish ?? order.value?.best ?? null)

onMounted(load)

// Quick-add chips: a tap adds the item to the fridge list (the typed list still works the same).
const QUICK = ['eggs', 'rice', 'spinach', 'chicken', 'tomato', 'cheese', 'onion', 'pasta', 'milk', 'tofu']
const inFridge = computed(() => form.fridge.split(/[\n,]/).map(item => item.trim().toLowerCase()).filter(Boolean))
function toggleItem(item: string) {
  const items = inFridge.value.includes(item) ? inFridge.value.filter(x => x !== item) : [...inFridge.value, item]
  form.fridge = items.join(', ')
}
// Which station is working now: from the job's latest progress line, only while cooking.
const working = computed(() => order.value?.status === 'running' ? stationOf(order.value.progress?.at(-1)) : null)
const tries = computed(() => attemptText(order.value?.progress ?? []))

function cook() {
  // One item per line or comma. The kitchen checks the list again (at most 30 items, 60 letters each).
  const ingredients = form.fridge.split(/[\n,]/).map(item => item.trim()).filter(Boolean)
  place({ ingredients, allergies: form.allergies, servings: form.servings })
}
</script>

<template>
  <section class="mt-2 flex flex-col gap-4" data-game="kitchen">
    <header class="glass p-5 relative overflow-hidden">
      <div aria-hidden="true" class="absolute -right-4 -top-4 text-8xl opacity-20 float">🍳</div>
      <p class="font-display text-accent tracking-[0.25em] text-sm">FRIDGE WARS</p>
      <h1 class="glow-title font-display text-3xl sm:text-4xl font-extrabold text-accent">The AI kitchen crew</h1>
      <p class="mt-2 max-w-3xl">Tell the kitchen what is in your fridge. The inspector checks it, the chef cooks, the nutritionist checks allergies, and the critic scores out of 10.</p>
    </header>

    <GameTutorial game="kitchen" :steps="[
      { icon: '🧊', text: 'Tap the food in your fridge or type it in. Tick any allergies on the order ticket.' },
      { icon: '👩‍🍳', text: 'Watch the crew: the inspector, the chef, the allergy check and the critic light up as they work.' },
      { icon: '⭐', text: 'The critic scores out of 10. Under 7 means a redo, up to 3 tries. Allergies are never served.' },
    ]" />
    <ProblemBanner :problem="problem" />

    <form v-if="!order" class="grid gap-4 lg:grid-cols-[3fr_2fr]" @submit.prevent="cook">
      <div class="glass p-5 flex flex-col gap-3">
        <h2 class="font-display text-2xl font-bold">🧊 Your fridge</h2>
        <div class="flex flex-wrap gap-2" aria-label="Quick add">
          <button v-for="item in QUICK" :key="item" type="button" class="chip capitalize" :aria-pressed="inFridge.includes(item)" @click="toggleItem(item)">{{ item }}</button>
        </div>
        <label class="label">Or type your items (one per line or comma)
          <textarea v-model="form.fridge" class="field font-normal" rows="4" required maxlength="2000" placeholder="eggs, rice, spinach, chicken" />
        </label>
        <label class="label">Servings
          <input v-model.number="form.servings" class="field w-28 font-normal" type="number" min="1" max="8" required>
        </label>
      </div>

      <!-- The order ticket: the allergies are pinned at the top. -->
      <div class="glass p-5 flex flex-col gap-3 border-dashed">
        <h2 class="font-display text-2xl font-bold">🧾 Order ticket</h2>
        <fieldset>
          <legend class="font-bold mb-2">Allergies: the kitchen will never serve these</legend>
          <div class="flex flex-wrap gap-2">
            <label v-for="name in allergens" :key="name" class="chip capitalize cursor-pointer">
              <input v-model="form.allergies" type="checkbox" :value="name" class="sr-only"> {{ name }}
            </label>
          </div>
        </fieldset>
        <p v-if="form.allergies.length"><StatusBadge kind="warn">Allergies: {{ form.allergies.join(', ') }}</StatusBadge></p>
        <button class="btn btn-game btn-lg mt-auto" :disabled="busy">{{ busy ? 'Sending to the kitchen…' : '🔥 Start cooking' }}</button>
      </div>
    </form>

    <template v-else>
      <!-- Four stations, one per crew member. The job's progress lines decide which one lights up. -->
      <div class="grid gap-3 grid-cols-2 lg:grid-cols-4" aria-live="polite">
        <div v-for="station in STATIONS" :key="station.id" class="card text-center"
             :style="working === station.id ? 'border-color: var(--accent); box-shadow: 0 0 28px var(--accent)' : ''">
          <p class="text-5xl" :class="{ float: working === station.id }" aria-hidden="true">{{ station.icon }}</p>
          <p class="font-bold">{{ station.name }}</p>
          <p class="hint">{{ station.place }}</p>
          <p v-if="working === station.id" class="text-accent font-bold">● Working</p>
          <p v-if="lastLineFor(order.progress ?? [], station.id)" class="text-sm mt-1">“{{ lastLineFor(order.progress ?? [], station.id) }}”</p>
          <p v-else class="hint text-sm mt-1">Not reported yet</p>
        </div>
      </div>

      <div class="glass p-5" aria-live="polite">
        <div class="flex flex-wrap items-center gap-3 mb-2">
          <h2 class="font-display text-2xl font-bold">
            <span v-if="order.status === 'running'">👩‍🍳 Cooking…</span>
            <span v-else-if="order.status === 'served'">🍽️ Served!</span>
            <span v-else-if="order.status === 'refused'">Not served</span>
            <span v-else>Kitchen problem</span>
          </h2>
          <span v-if="tries" class="badge text-accent">Try {{ tries }}</span>
          <StatusBadge v-if="order.status === 'refused'" kind="danger">Not served</StatusBadge>
          <StatusBadge v-if="order.status === 'failed'" kind="danger">Kitchen problem</StatusBadge>
        </div>
        <ol class="text-sm list-decimal pl-5">
          <li v-for="(step, index) in order.progress" :key="index" :class="step.startsWith('Allergy check: failed') ? 'text-danger font-bold' : 'text-white/80'">{{ step }}</li>
        </ol>
        <p v-if="order.rejected?.length" class="mt-2"><StatusBadge kind="warn">Set aside for your allergies: {{ order.rejected.join(', ') }}</StatusBadge></p>
        <p v-if="order.status !== 'running'" class="mt-2 text-lg">{{ order.message }}</p>
        <div v-if="order.status === 'running'" class="flex flex-col gap-2 mt-3" aria-hidden="true">
          <div class="skeleton h-4 w-2/3" /><div class="skeleton h-4 w-1/2" />
        </div>
      </div>

      <!-- The recipe card: the plate, then the steps, then nutrition. Stars use the server's score. -->
      <article v-if="dish" class="card" style="border-color: var(--accent)">
        <p v-if="order.status === 'refused'" class="hint mb-1">Your best attempt (not served):</p>
        <div class="flex flex-wrap items-center gap-4">
          <p class="text-7xl" aria-hidden="true">🍽️</p>
          <div>
            <h2 class="font-display text-3xl font-extrabold">{{ dish.recipe.title }}</h2>
            <p class="text-2xl" :aria-label="`Critic score ${dish.score} out of 10`">
              <span v-for="n in 10" :key="n" aria-hidden="true" class="inline-block star" :style="{ animationDelay: `${n * 120}ms` }"
                    :class="n <= dish.score ? 'text-quiz' : 'text-white/20'">★</span>
              <span class="ml-2 font-bold">{{ dish.score }}/10</span>
            </p>
            <p class="hint">{{ dish.nutrition.calories_per_serving }} kcal per serving</p>
          </div>
        </div>
        <div class="grid gap-4 md:grid-cols-2 mt-4">
          <div><h3 class="font-bold text-accent">Ingredients</h3><ul class="list-disc pl-5"><li v-for="item in dish.recipe.ingredients" :key="item">{{ item }}</li></ul></div>
          <div><h3 class="font-bold text-accent">Steps</h3><ol class="list-decimal pl-5"><li v-for="(step, index) in dish.recipe.steps" :key="index">{{ step }}</li></ol></div>
        </div>
        <p class="mt-3"><strong>⭐ Critic says:</strong> {{ dish.comment }}</p>
        <p><strong>🥗 Nutrition tip:</strong> {{ dish.nutrition.tip }}</p>
        <p v-if="dish.improvement"><strong>💡 To do better:</strong> {{ dish.improvement }}</p>
        <div v-if="order.rounds?.length" class="mt-3">
          <h3 class="font-bold text-accent">Every try</h3>
          <ol class="flex flex-wrap gap-2 mt-1">
            <li v-for="round in order.rounds" :key="round.attempt" class="badge">Try {{ round.attempt }}: {{ round.score }}/10</li>
          </ol>
        </div>
      </article>

      <div v-if="order.status !== 'running'" class="flex flex-wrap gap-3">
        <button class="btn btn-game" @click="newOrder">Cook something else</button>
        <NuxtLink to="/games/kitchen/leaderboard" class="btn btn-quiet">Leaderboard</NuxtLink>
        <NuxtLink to="/" class="btn btn-quiet">Back to Arcadia</NuxtLink>
      </div>
    </template>
  </section>
</template>

<style scoped>
/* The stars appear one by one (a slow reveal, not a flash). */
.star { animation: pop 300ms both; }
@keyframes pop { from { opacity: 0; transform: scale(0.4); } }
</style>
