<script setup lang="ts">
import type { Mood } from '~/utils/quiz'

// The quiz contestants as small moving characters (original SVG art, moved with CSS), by the ID the server
// uses: rookie (Zippy Lee), professor (Professor Aminah Hart), joker (Captain Pun). Anyone else is the player,
// drawn with their own avatar. Decoration only: the name is always written next to it in words.
const props = defineProps<{ id: string; mood?: Mood; size?: number }>()
const { avatar } = useAvatar()
const mood = computed(() => props.mood ?? 'idle')
const happy = computed(() => mood.value === 'happy')
const sad = computed(() => mood.value === 'sad')
// The mouth: a smile, a big open grin when happy, a small frown when sad.
const mouth = computed(() => sad.value ? 'M33 41 Q40 36 47 41' : happy.value ? 'M31 36 Q40 48 49 36 Z' : 'M32 37 Q40 44 48 37')
</script>

<template>
  <div class="figure inline-block" :class="[`who-${['rookie', 'professor', 'joker'].includes(id) ? id : 'you'}`, `mood-${mood}`]" aria-hidden="true">
    <div class="body-move">
      <AvatarFigure v-if="!['rookie', 'professor', 'joker'].includes(id)" :avatar="avatar" :size="size ?? 64" />

      <!-- Zippy Lee, the Rookie: spiky hair, a green hoodie with a lightning bolt; bounces, always in a hurry. -->
      <svg v-else-if="id === 'rookie'" :width="size ?? 64" :height="(size ?? 64) * 1.25" viewBox="0 0 80 100">
        <rect x="28" y="80" width="9" height="16" rx="3" fill="#1e293b" /><rect x="43" y="80" width="9" height="16" rx="3" fill="#1e293b" />
        <g class="arm-left"><rect x="11" y="52" width="10" height="24" rx="4" fill="#16a34a" /></g>
        <g class="arm-right"><rect x="59" y="52" width="10" height="24" rx="4" fill="#16a34a" /></g>
        <rect x="20" y="50" width="40" height="34" rx="8" fill="#22c55e" />
        <polygon points="42,56 35,68 40,68 37,78 46,64 41,64 44,56" fill="#facc15" />
        <rect x="20" y="12" width="40" height="38" rx="12" fill="#fcd9b6" />
        <polygon class="hair" points="18,24 22,4 30,14 36,0 44,12 52,2 56,14 62,8 62,24" fill="#f97316" />
        <circle cx="32" cy="28" r="5" fill="white" /><circle cx="48" cy="28" r="5" fill="white" />
        <circle class="eye" cx="33" cy="29" r="2.6" fill="#0f172a" /><circle class="eye" cx="49" cy="29" r="2.6" fill="#0f172a" />
        <path :d="mouth" fill="#7f1d1d" stroke="#7f1d1d" stroke-width="2" stroke-linecap="round" />
      </svg>

      <!-- Professor Aminah Hart: round glasses, a graduation cap with a swinging tassel, a book; nods as she thinks. -->
      <svg v-else-if="id === 'professor'" :width="size ?? 64" :height="(size ?? 64) * 1.25" viewBox="0 0 80 100">
        <rect x="28" y="80" width="9" height="16" rx="3" fill="#312e81" /><rect x="43" y="80" width="9" height="16" rx="3" fill="#312e81" />
        <g class="arm-left"><rect x="11" y="52" width="10" height="24" rx="4" fill="#6d28d9" /></g>
        <g class="arm-right"><rect x="59" y="52" width="10" height="24" rx="4" fill="#6d28d9" /></g>
        <rect x="20" y="50" width="40" height="34" rx="6" fill="#7c3aed" />
        <polygon points="34,50 40,62 46,50" fill="#f5f3ff" />
        <rect x="27" y="64" width="26" height="16" rx="2" fill="#b91c1c" /><line x1="40" y1="64" x2="40" y2="80" stroke="#7f1d1d" stroke-width="2" />
        <g class="head-nod">
          <rect x="20" y="14" width="40" height="36" rx="12" fill="#e0a77a" />
          <path d="M18 30 Q18 12 40 12 Q62 12 62 30 L58 30 Q56 18 40 18 Q24 18 22 30 Z" fill="#3f2a1d" />
          <circle cx="32" cy="29" r="6" fill="white" stroke="#0f172a" stroke-width="2" /><circle cx="48" cy="29" r="6" fill="white" stroke="#0f172a" stroke-width="2" />
          <line x1="38" y1="29" x2="42" y2="29" stroke="#0f172a" stroke-width="2" />
          <circle class="eye" cx="32" cy="30" r="2.2" fill="#0f172a" /><circle class="eye" cx="48" cy="30" r="2.2" fill="#0f172a" />
          <path :d="mouth" fill="#7f1d1d" stroke="#7f1d1d" stroke-width="2" stroke-linecap="round" />
          <polygon points="12,12 40,2 68,12 40,22" fill="#0f172a" />
          <rect x="30" y="12" width="20" height="6" fill="#0f172a" />
          <g class="tassel"><line x1="40" y1="12" x2="62" y2="14" stroke="#facc15" stroke-width="2" /><line x1="62" y1="14" x2="62" y2="26" stroke="#facc15" stroke-width="3" /></g>
        </g>
      </svg>

      <!-- Captain Pun, the Joker: a captain's hat, a red nose and a spinning bow tie; wobbles about. -->
      <svg v-else :width="size ?? 64" :height="(size ?? 64) * 1.25" viewBox="0 0 80 100">
        <rect x="28" y="80" width="9" height="16" rx="3" fill="#1e3a8a" /><rect x="43" y="80" width="9" height="16" rx="3" fill="#1e3a8a" />
        <g class="arm-left"><rect x="11" y="52" width="10" height="24" rx="4" fill="#f8fafc" /></g>
        <g class="arm-right"><rect x="59" y="52" width="10" height="24" rx="4" fill="#f8fafc" /></g>
        <rect x="20" y="50" width="40" height="34" rx="8" fill="#f8fafc" />
        <rect x="20" y="58" width="40" height="5" fill="#2563eb" /><rect x="20" y="68" width="40" height="5" fill="#2563eb" /><rect x="20" y="78" width="40" height="5" fill="#2563eb" />
        <g class="bow"><polygon points="30,48 40,53 30,58" fill="#e11d48" /><polygon points="50,48 40,53 50,58" fill="#e11d48" /><circle cx="40" cy="53" r="3" fill="#be123c" /></g>
        <rect x="20" y="14" width="40" height="36" rx="14" fill="#fde7d4" />
        <circle cx="32" cy="27" r="5" fill="white" /><circle cx="48" cy="27" r="5" fill="white" />
        <circle class="eye" cx="32" cy="28" r="2.5" fill="#0f172a" /><circle class="eye" cx="48" cy="28" r="2.5" fill="#0f172a" />
        <circle class="nose" cx="40" cy="34" r="4.5" fill="#ef4444" />
        <path :d="mouth" fill="#7f1d1d" stroke="#7f1d1d" stroke-width="2" stroke-linecap="round" />
        <rect x="16" y="8" width="48" height="10" rx="4" fill="#f8fafc" stroke="#1e3a8a" stroke-width="2" />
        <rect x="14" y="16" width="52" height="5" rx="2" fill="#1e3a8a" />
        <circle cx="40" cy="12" r="3" fill="#facc15" />
      </svg>
    </div>
  </div>
</template>

<style scoped>
/* Every part turns around its own middle. Motion off (Settings or the computer) stops all of this in main.css. */
svg * { transform-box: fill-box; transform-origin: center; }
.arm-left, .arm-right { transform-origin: top center; }
.head-nod { transform-origin: bottom center; }
.tassel { transform-origin: 0% 0%; }

/* Idle: each contestant moves in their own way. */
.who-rookie.mood-idle .body-move { animation: bounce 0.7s ease-in-out infinite; }
.who-rookie .hair { animation: wiggle 1.4s ease-in-out infinite; }
.who-professor.mood-idle .head-nod { animation: nod 2.4s ease-in-out infinite; }
.who-professor .tassel { animation: swing 1.8s ease-in-out infinite; }
.who-joker.mood-idle .body-move { animation: wobble 1.6s ease-in-out infinite; }
.who-joker .bow { animation: spin 2.5s linear infinite; }
.who-joker .nose { animation: honk 1.2s ease-in-out infinite; }
.who-you.mood-idle .body-move { animation: bounce 1.6s ease-in-out infinite; }
.eye { animation: blink 4s infinite; }

/* Happy: a jump with both arms up. Sad: a slow droop, a little grey. */
.mood-happy .body-move { animation: jump 0.6s ease-out infinite alternate; }
.mood-happy .arm-left { animation: wave-left 0.3s ease-in-out infinite alternate; }
.mood-happy .arm-right { animation: wave-right 0.3s ease-in-out infinite alternate; }
.mood-sad .body-move { animation: droop 0.8s ease-out both; filter: saturate(0.5); }

@keyframes bounce { 50% { transform: translateY(-4px); } }
@keyframes wobble { 25% { transform: rotate(-5deg); } 75% { transform: rotate(5deg); } }
@keyframes nod { 50% { transform: rotate(4deg) translateY(1px); } }
@keyframes swing { 50% { transform: rotate(18deg); } }
@keyframes spin { 50% { transform: rotate(180deg) scale(1.15); } to { transform: rotate(360deg); } }
@keyframes honk { 50% { transform: scale(1.25); } }
@keyframes wiggle { 50% { transform: skewX(6deg); } }
@keyframes blink { 0%, 94%, 100% { transform: scaleY(1); } 97% { transform: scaleY(0.1); } }
@keyframes jump { from { transform: translateY(0) scale(1, 1); } to { transform: translateY(-12px) scale(1.04, 0.97); } }
@keyframes wave-left { from { transform: rotate(150deg); } to { transform: rotate(175deg); } }
@keyframes wave-right { from { transform: rotate(-150deg); } to { transform: rotate(-175deg); } }
@keyframes droop { to { transform: translateY(4px) rotate(-6deg) scale(0.96); } }
</style>
