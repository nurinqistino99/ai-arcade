<script setup lang="ts">
import type { Problem } from '~/types'

// Shows any error in plain words with what to do next. For "too many tries" (429) it counts down the
// Retry-After seconds the server sent; the server still decides when the player may try again.
const props = defineProps<{ problem: Problem | null }>()
const left = ref(0)
let timer: ReturnType<typeof setInterval> | undefined

watch(() => props.problem, (problem) => {
  clearInterval(timer)
  left.value = problem?.retryAfter ?? 0
  if (left.value > 0) timer = setInterval(() => { left.value = Math.max(0, left.value - 1) }, 1000)
}, { immediate: true })
onUnmounted(() => clearInterval(timer))

const text = computed(() => {
  const problem = props.problem
  if (!problem) return ''
  if (problem.status === 429) return left.value > 0 ? `Too many tries. Try again in ${left.value} seconds.` : 'You can try again now.'
  return problem.message
})
</script>

<template>
  <div v-if="problem" role="alert" class="glass border-red-400/60 my-3 px-4 py-3 flex gap-3 items-start">
    <span aria-hidden="true" class="text-2xl">⚠️</span>
    <p><strong class="block">Something needs your attention</strong>{{ text }}</p>
  </div>
</template>
