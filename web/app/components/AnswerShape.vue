<script setup lang="ts">
import type { Shape } from '~/utils/theme'

// The shape that goes with a quiz answer (A triangle, B circle, C square, D star), drawn in white.
// Decorative: the letter next to it is what a screen reader reads.
defineProps<{ shape: Shape; size?: number }>()
</script>

<template>
  <svg :width="size ?? 28" :height="size ?? 28" viewBox="0 0 24 24" aria-hidden="true" fill="white">
    <polygon v-if="shape === 'triangle'" points="12,3 22,21 2,21" />
    <circle v-else-if="shape === 'circle'" cx="12" cy="12" r="10" />
    <rect v-else-if="shape === 'square'" x="3" y="3" width="18" height="18" rx="2" />
    <polygon v-else points="12,2 14.9,8.6 22,9.3 16.6,14 18.2,21 12,17.3 5.8,21 7.4,14 2,9.3 9.1,8.6" />
  </svg>
</template>
