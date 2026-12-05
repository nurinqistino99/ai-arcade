<script setup lang="ts">
import { partColour, type Avatar } from '~/utils/avatar'

// A blocky, cheerful avatar drawn with plain SVG shapes (original art). Decorative: the page says the
// player's name in words next to it.
const props = defineProps<{ avatar: Avatar; size?: number }>()
const colour = (part: keyof Avatar) => partColour(part, props.avatar[part])
</script>

<template>
  <svg :width="size ?? 120" :height="(size ?? 120) * 1.25" viewBox="0 0 80 100" aria-hidden="true">
    <!-- legs and body -->
    <rect x="27" y="78" width="11" height="18" rx="3" fill="#1e293b" />
    <rect x="42" y="78" width="11" height="18" rx="3" fill="#1e293b" />
    <rect x="22" y="48" width="36" height="34" rx="6" :fill="colour('outfit')" />
    <rect x="12" y="50" width="10" height="26" rx="4" :fill="colour('body')" />
    <rect x="58" y="50" width="10" height="26" rx="4" :fill="colour('body')" />
    <rect v-if="avatar.outfit === 'apron'" x="28" y="56" width="24" height="24" rx="3" fill="#fff7ed" />
    <rect v-if="avatar.outfit === 'hoodie'" x="32" y="48" width="16" height="7" rx="3" fill="#1d4ed8" />
    <line v-if="avatar.outfit === 'coat'" x1="40" y1="50" x2="40" y2="82" stroke="#44403c" stroke-width="2" />
    <polygon v-if="avatar.accessory === 'star'" points="48,58 50,63 55,63 51,66 53,71 48,68 43,71 45,66 41,63 46,63" fill="#facc15" />
    <!-- head -->
    <rect x="18" y="10" width="44" height="40" rx="9" :fill="colour('body')" />
    <!-- hair -->
    <polygon v-if="avatar.hair === 'spiky'" points="16,18 22,2 30,12 38,0 46,12 54,2 58,12 64,18" :fill="colour('hair')" />
    <path v-if="avatar.hair === 'bob'" d="M15 32 Q14 6 40 6 Q66 6 65 32 L60 32 Q60 14 40 14 Q20 14 20 32 Z" :fill="colour('hair')" />
    <g v-if="avatar.hair === 'cap'">
      <rect x="16" y="6" width="48" height="12" rx="6" :fill="colour('hair')" />
      <rect x="50" y="14" width="22" height="5" rx="2" :fill="colour('hair')" />
    </g>
    <!-- face -->
    <g v-if="avatar.accessory === 'glasses'" fill="none" stroke="#e5e7eb" stroke-width="2">
      <circle cx="31" cy="28" r="6" /><circle cx="49" cy="28" r="6" /><line x1="37" y1="28" x2="43" y2="28" />
    </g>
    <g v-if="avatar.expression === 'cool'">
      <rect x="24" y="24" width="14" height="7" rx="2" fill="#0b1026" /><rect x="42" y="24" width="14" height="7" rx="2" fill="#0b1026" />
      <rect x="37" y="26" width="6" height="2" fill="#0b1026" />
    </g>
    <g v-else fill="#0b1026">
      <circle cx="31" cy="28" :r="avatar.expression === 'wow' ? 3.5 : 2.5" /><circle cx="49" cy="28" :r="avatar.expression === 'wow' ? 3.5 : 2.5" />
    </g>
    <path v-if="avatar.expression === 'smile' || avatar.expression === 'cool'" d="M32 38 Q40 44 48 38" stroke="#0b1026" stroke-width="2.5" fill="none" stroke-linecap="round" />
    <path v-if="avatar.expression === 'grin'" d="M30 36 Q40 48 50 36 Z" fill="#0b1026" />
    <circle v-if="avatar.expression === 'wow'" cx="40" cy="40" r="4" fill="#0b1026" />
    <g v-if="avatar.accessory === 'headset'">
      <path d="M16 28 Q16 4 40 4 Q64 4 64 28" stroke="#f87171" stroke-width="3" fill="none" />
      <rect x="12" y="24" width="7" height="12" rx="3" fill="#f87171" /><rect x="61" y="24" width="7" height="12" rx="3" fill="#f87171" />
    </g>
  </svg>
</template>
