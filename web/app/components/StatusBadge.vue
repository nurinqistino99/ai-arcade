<script setup lang="ts">
import { COLOURS, STATUS, type StatusKind } from '~/utils/theme'

// A status shown three ways at once: colour, icon and word (colour is never the only signal).
// The slot replaces the default word, for example "Allergy problem".
const props = defineProps<{ kind: StatusKind }>()
const status = computed(() => STATUS[props.kind])
</script>

<template>
  <span class="badge" :style="{ color: COLOURS[status.colour] }">
    <span aria-hidden="true">{{ status.icon }}</span>
    <slot>{{ status.word }}</slot>
  </span>
</template>
