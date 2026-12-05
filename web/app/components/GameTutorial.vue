<script setup lang="ts">
// A 3-step first-time tutorial on a game screen. It can be skipped, and once closed it is remembered on this
// device (localStorage, wrapped in try/catch) so it does not come back.
const props = defineProps<{ game: string; steps: { icon: string; text: string }[] }>()
const key = `arcade.tutorial.${props.game}`
const open = ref(false)
const step = ref(0)

onMounted(() => {
  try { open.value = localStorage.getItem(key) !== 'done' } catch { open.value = true }
})
function close() {
  open.value = false
  try { localStorage.setItem(key, 'done') } catch { /* it will show again next time: fine */ }
}
</script>

<template>
  <div v-if="open" class="card" role="dialog" aria-labelledby="tutorial-title" style="border-color: var(--accent)">
    <div class="flex items-start gap-4">
      <p class="text-5xl" aria-hidden="true">{{ steps[step]!.icon }}</p>
      <div class="flex-1">
        <h2 id="tutorial-title" class="font-display text-xl font-bold text-accent">How to play · step {{ step + 1 }} of {{ steps.length }}</h2>
        <p class="text-lg">{{ steps[step]!.text }}</p>
      </div>
    </div>
    <div class="flex flex-wrap gap-2 mt-3 justify-end">
      <button class="btn btn-quiet" @click="close">Skip</button>
      <button v-if="step > 0" class="btn btn-quiet" @click="step--">Back</button>
      <button v-if="step < steps.length - 1" class="btn btn-game" @click="step++">Next</button>
      <button v-else class="btn btn-game" @click="close">Let's play!</button>
    </div>
  </div>
</template>
