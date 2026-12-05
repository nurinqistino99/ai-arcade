<script setup lang="ts">
import type { Station } from '~/utils/kitchen'

// A small moving scene for each kitchen station (original SVG art). It always moves gently, and faster
// with a glow while that station is working. Decoration only: the station's name is written under it.
defineProps<{ station: Station; working?: boolean }>()
</script>

<template>
  <svg viewBox="0 0 120 90" class="scene w-full max-w-[9rem] h-auto mx-auto" :class="{ busy: working }" aria-hidden="true">
    <!-- Fridge: the inspector's magnifying glass sweeps along the shelves; ticks pop up. -->
    <g v-if="station === 'pantry'">
      <rect x="30" y="8" width="44" height="76" rx="6" fill="#e2e8f0" stroke="#94a3b8" stroke-width="2" />
      <line x1="30" y1="30" x2="74" y2="30" stroke="#94a3b8" stroke-width="2" />
      <rect x="34" y="34" width="36" height="46" rx="3" fill="#bae6fd" />
      <line x1="34" y1="50" x2="70" y2="50" stroke="white" stroke-width="2" /><line x1="34" y1="66" x2="70" y2="66" stroke="white" stroke-width="2" />
      <circle cx="42" cy="45" r="4" fill="#fde68a" /><circle cx="56" cy="44" r="5" fill="#ef4444" /><rect x="40" y="57" width="9" height="8" rx="2" fill="#fef3c7" />
      <rect x="55" y="56" width="10" height="9" rx="2" fill="#86efac" /><circle cx="46" cy="75" r="4" fill="#fb923c" />
      <rect x="70" y="14" width="3" height="12" rx="1.5" fill="#64748b" />
      <g class="scan"><circle cx="52" cy="52" r="10" fill="rgb(255 255 255 / 0.35)" stroke="#334155" stroke-width="3" /><line x1="59" y1="59" x2="68" y2="68" stroke="#334155" stroke-width="4" stroke-linecap="round" /></g>
      <text class="tick t1" x="84" y="30" font-size="14" fill="#22c55e">✔</text>
      <text class="tick t2" x="92" y="52" font-size="14" fill="#22c55e">✔</text>
    </g>

    <!-- Stove: flames flicker under the pan, the egg flips, steam rises. -->
    <g v-else-if="station === 'stove'">
      <rect x="14" y="62" width="92" height="22" rx="4" fill="#334155" />
      <circle cx="40" cy="73" r="5" fill="#1e293b" /><circle cx="80" cy="73" r="5" fill="#1e293b" />
      <g class="flames"><path d="M44 60 Q48 50 52 60 Z" fill="#f97316" /><path d="M54 60 Q60 46 66 60 Z" fill="#facc15" /><path d="M68 60 Q72 50 76 60 Z" fill="#f97316" /></g>
      <g class="pan"><ellipse cx="60" cy="56" rx="26" ry="6" fill="#475569" /><rect x="84" y="53" width="26" height="5" rx="2.5" fill="#1e293b" /></g>
      <g class="egg"><ellipse cx="60" cy="50" rx="11" ry="4" fill="white" /><circle cx="60" cy="49" r="3.5" fill="#facc15" /></g>
      <path class="steam s1" d="M48 36 q-4 -6 0 -12 q4 -6 0 -12" fill="none" stroke="rgb(255 255 255 / 0.6)" stroke-width="2.5" stroke-linecap="round" />
      <path class="steam s2" d="M70 36 q-4 -6 0 -12 q4 -6 0 -12" fill="none" stroke="rgb(255 255 255 / 0.6)" stroke-width="2.5" stroke-linecap="round" />
    </g>

    <!-- Counter: the salad leaves bob, the allergy clipboard gets its tick. -->
    <g v-else-if="station === 'counter'">
      <rect x="6" y="74" width="108" height="10" rx="3" fill="#a16207" />
      <path d="M18 54 Q40 84 62 54 Z" fill="#f8fafc" stroke="#cbd5e1" stroke-width="2" />
      <g class="leaf l1"><ellipse cx="30" cy="52" rx="8" ry="4" fill="#22c55e" /></g>
      <g class="leaf l2"><ellipse cx="42" cy="48" rx="8" ry="4" fill="#16a34a" /></g>
      <g class="leaf l3"><circle cx="50" cy="52" r="4" fill="#ef4444" /></g>
      <g class="leaf l4"><ellipse cx="36" cy="54" rx="5" ry="3" fill="#facc15" /></g>
      <g class="board"><rect x="72" y="18" width="34" height="50" rx="3" fill="#fef3c7" stroke="#a16207" stroke-width="2" /><rect x="82" y="14" width="14" height="7" rx="2" fill="#64748b" />
        <line x1="78" y1="32" x2="100" y2="32" stroke="#94a3b8" stroke-width="2" /><line x1="78" y1="42" x2="100" y2="42" stroke="#94a3b8" stroke-width="2" /><line x1="78" y1="52" x2="94" y2="52" stroke="#94a3b8" stroke-width="2" />
        <path class="check" d="M80 58 l5 5 l12 -14" fill="none" stroke="#22c55e" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" /></g>
    </g>

    <!-- Judge's table: the cover lifts off the plate, stars twinkle, the score card flips. -->
    <g v-else>
      <rect x="6" y="74" width="108" height="10" rx="3" fill="#7c3aed" />
      <ellipse cx="46" cy="70" rx="30" ry="6" fill="#f8fafc" />
      <ellipse cx="46" cy="64" rx="14" ry="5" fill="#fb923c" /><circle cx="40" cy="61" r="3" fill="#22c55e" /><circle cx="52" cy="62" r="3" fill="#ef4444" />
      <g class="cloche"><path d="M20 66 Q20 34 46 34 Q72 34 72 66 Z" fill="#cbd5e1" stroke="#94a3b8" stroke-width="2" /><circle cx="46" cy="32" r="4" fill="#94a3b8" /></g>
      <g class="card"><rect x="84" y="30" width="26" height="34" rx="3" fill="white" stroke="#facc15" stroke-width="2" /><text x="97" y="53" font-size="14" font-weight="800" text-anchor="middle" fill="#0b1026">10</text></g>
      <text class="spark k1" x="12" y="24" font-size="12" fill="#facc15">★</text>
      <text class="spark k2" x="74" y="18" font-size="10" fill="#facc15">★</text>
      <text class="spark k3" x="100" y="22" font-size="12" fill="#facc15">★</text>
    </g>
  </svg>
</template>

<style scoped>
svg * { transform-box: fill-box; transform-origin: center; }
.scene { overflow: visible; }
.busy { filter: drop-shadow(0 0 10px var(--accent)); }
.busy * { animation-duration: 0.6s !important; }

.scan { animation: scan 2.4s ease-in-out infinite; }
@keyframes scan { 0%, 100% { transform: translate(-10px, -8px); } 50% { transform: translate(10px, 14px); } }
.tick { animation: tick 2.4s ease-out infinite; opacity: 0; }
.t2 { animation-delay: 1.2s; }
@keyframes tick { 10% { opacity: 1; transform: translateY(0) scale(1.3); } 60% { opacity: 1; transform: translateY(-6px) scale(1); } 100% { opacity: 0; } }

.flames { animation: flicker 0.35s ease-in-out infinite alternate; transform-origin: bottom center; }
@keyframes flicker { to { transform: scaleY(1.25) scaleX(0.95); } }
.egg { animation: flip 1.6s ease-in-out infinite; }
@keyframes flip { 0%, 60%, 100% { transform: translateY(0) rotate(0); } 30% { transform: translateY(-22px) rotate(180deg); } }
.pan { animation: shake 1.6s ease-in-out infinite; transform-origin: 80% 50%; }
@keyframes shake { 25% { transform: rotate(-4deg); } 30% { transform: rotate(3deg); } }
.steam { animation: steam 2s ease-in infinite; opacity: 0; }
.s2 { animation-delay: 1s; }
@keyframes steam { 20% { opacity: 1; } 100% { opacity: 0; transform: translateY(-14px); } }

.leaf { animation: bob 1.4s ease-in-out infinite; }
.l2 { animation-delay: 0.3s; } .l3 { animation-delay: 0.6s; } .l4 { animation-delay: 0.9s; }
@keyframes bob { 50% { transform: translateY(-6px) rotate(15deg); } }
.board { animation: tilt 3s ease-in-out infinite; }
@keyframes tilt { 50% { transform: rotate(4deg); } }
.check { stroke-dasharray: 30; animation: draw 3s ease-in-out infinite; }
@keyframes draw { 0% { stroke-dashoffset: 30; } 40%, 100% { stroke-dashoffset: 0; } }

.cloche { animation: lift 3s ease-in-out infinite; transform-origin: 0% 100%; }
@keyframes lift { 0%, 20%, 100% { transform: translateY(0) rotate(0); } 45%, 75% { transform: translateY(-14px) rotate(-12deg); } }
.card { animation: card-flip 3s ease-in-out infinite; }
@keyframes card-flip { 0%, 40% { transform: scaleX(1); } 50% { transform: scaleX(0.05); } 60%, 100% { transform: scaleX(1); } }
.spark { animation: twinkle 1.5s ease-in-out infinite; }
.k2 { animation-delay: 0.5s; } .k3 { animation-delay: 1s; }
@keyframes twinkle { 50% { opacity: 0.2; transform: scale(0.5) rotate(40deg); } }
</style>
