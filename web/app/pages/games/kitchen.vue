<script setup lang="ts">
const { allergens, order, problem, busy, load, place, newOrder } = useKitchen()
const form = reactive({ fridge: '', allergies: [] as string[], servings: 2 })
const dish = computed(() => order.value?.dish ?? order.value?.best ?? null)

onMounted(load)

function cook() {
  // One item per line or comma. The kitchen checks the list again (at most 30 items, 60 letters each).
  const ingredients = form.fridge.split(/[\n,]/).map(item => item.trim()).filter(Boolean)
  place({ ingredients, allergies: form.allergies, servings: form.servings })
}
</script>

<template>
  <section class="mt-4 flex flex-col gap-4">
    <header class="glass p-5">
      <h1 class="font-display text-3xl font-bold text-kitchen">Fridge Wars</h1>
      <p class="text-white/80 mt-2">Tell the kitchen what is in your fridge. The chef cooks, the nutritionist checks, the critic scores out of 10.</p>
    </header>

    <ProblemBanner :problem="problem" />

    <form v-if="!order" class="glass p-5 flex flex-col gap-3" @submit.prevent="cook">
      <label>What is in your fridge?
        <textarea v-model="form.fridge" class="field" rows="4" required maxlength="2000" placeholder="eggs, rice, spinach, chicken" />
      </label>
      <fieldset>
        <legend class="mb-1">Allergies (the kitchen will never serve these)</legend>
        <div class="flex flex-wrap gap-3">
          <label v-for="name in allergens" :key="name" class="flex gap-1 items-center capitalize">
            <input v-model="form.allergies" type="checkbox" :value="name"> {{ name }}
          </label>
        </div>
      </fieldset>
      <label>Servings
        <input v-model.number="form.servings" class="field w-24" type="number" min="1" max="8" required>
      </label>
      <button class="btn" :disabled="busy">{{ busy ? 'Sending…' : 'Start cooking' }}</button>
    </form>

    <template v-else>
      <div class="glass p-5" aria-live="polite">
        <h2 class="font-bold mb-2">
          <span v-if="order.status === 'running'">👩‍🍳 Cooking… (try {{ order.attempts }})</span>
          <span v-else-if="order.status === 'served'">🍽️ Served!</span>
          <span v-else-if="order.status === 'refused'" class="text-red-300">🚫 Not served</span>
          <span v-else class="text-red-300">Kitchen problem</span>
        </h2>
        <ol class="text-sm text-white/80 list-decimal pl-5">
          <li v-for="(step, index) in order.progress" :key="index">{{ step }}</li>
        </ol>
        <p v-if="order.rejected?.length" class="mt-2 text-sm">Set aside for your allergies: <strong>{{ order.rejected.join(', ') }}</strong></p>
        <p v-if="order.status !== 'running'" class="mt-2">{{ order.message }}</p>
      </div>

      <article v-if="dish" class="glass p-5">
        <p v-if="order.status === 'refused'" class="text-sm text-white/60 mb-1">Your best attempt (not served):</p>
        <h2 class="font-display text-2xl font-bold">{{ dish.recipe.title }}</h2>
        <p class="mt-1">Critic: <strong>{{ dish.score }}/10</strong> · {{ dish.nutrition.calories_per_serving }} kcal per serving</p>
        <div class="grid gap-4 md:grid-cols-2 mt-3">
          <div><h3 class="font-bold">Ingredients</h3><ul class="list-disc pl-5"><li v-for="item in dish.recipe.ingredients" :key="item">{{ item }}</li></ul></div>
          <div><h3 class="font-bold">Steps</h3><ol class="list-decimal pl-5"><li v-for="(step, index) in dish.recipe.steps" :key="index">{{ step }}</li></ol></div>
        </div>
        <p class="mt-3"><strong>Critic says:</strong> {{ dish.comment }}</p>
        <p><strong>Nutrition tip:</strong> {{ dish.nutrition.tip }}</p>
      </article>

      <div v-if="order.status !== 'running'" class="flex gap-3">
        <button class="btn" @click="newOrder">Cook something else</button>
        <NuxtLink to="/games/kitchen/leaderboard" class="btn btn-quiet">Leaderboard</NuxtLink>
      </div>
    </template>
  </section>
</template>
