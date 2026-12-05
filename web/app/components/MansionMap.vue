<script setup lang="ts">
import type { Place } from '~/types'

// The mansion as a real floor plan seen from above: thick outer walls, four rooms around a hall with the grand
// staircase, a ticking clock and the front door. Each room has its own moving scene; rooms not searched yet are
// covered in drifting fog. Clicking a room searches it (the game decides what is found there).
const props = defineProps<{ rooms: Place[]; searched: string[]; here?: string; clues: (roomId: string) => number; locked: boolean }>()
const emit = defineEmits<{ search: [roomId: string] }>()
const { avatar } = useAvatar()
const left = computed(() => props.rooms.filter((_, index) => index % 2 === 0))
const right = computed(() => props.rooms.filter((_, index) => index % 2 === 1))
const kind = (name: string) => ({ Library: 'library', Kitchen: 'kitchen', Conservatory: 'conservatory', 'Dining Room': 'dining' } as Record<string, string>)[name] ?? 'other'
</script>

<template>
  <div class="mansion relative mx-auto max-w-4xl">
    <!-- the roof line and the house name, like the top of a real map -->
    <div class="roof mx-auto" aria-hidden="true"><span class="moon" /></div>
    <div class="plan grid gap-0">
      <template v-for="(column, side) in [left, right]" :key="side">
        <div class="flex flex-col" :style="{ gridColumn: side === 0 ? 1 : 3, gridRow: 1 }">
          <button v-for="room in column" :key="room.id" type="button" class="room relative flex-1 text-left overflow-hidden"
                  :class="[`room-${kind(room.name)}`, { open: searched.includes(room.id), here: here === room.id }, side === 0 ? 'door-right' : 'door-left']"
                  :aria-label="`${room.name}: ${searched.includes(room.id) ? `searched, ${clues(room.id)} clue${clues(room.id) === 1 ? '' : 's'} found` : 'in fog, click to search'}${here === room.id ? ', you are here' : ''}`"
                  :disabled="locked || searched.includes(room.id)" @click="emit('search', room.id)">
            <!-- the room's own moving scene -->
            <svg viewBox="0 0 200 120" class="scene absolute inset-0 w-full h-full" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
              <g v-if="kind(room.name) === 'library'">
                <rect x="10" y="10" width="180" height="56" fill="#3b1d0f" />
                <g v-for="shelf in 2" :key="shelf">
                  <rect x="10" :y="10 + shelf * 27" width="180" height="4" fill="#78350f" />
                  <rect v-for="n in 16" :key="n" :class="{ wiggle: n === 6 && shelf === 1 }" :x="14 + n * 10.5" :y="10 + (shelf - 1) * 27 + 6 + (n % 3)" width="8" :height="20 - (n % 3)"
                        :fill="['#7c3aed', '#b91c1c', '#15803d', '#a16207', '#1d4ed8'][n % 5]" />
                </g>
                <rect x="60" y="82" width="80" height="26" rx="4" fill="#7c2d12" />
                <rect x="96" y="70" width="6" height="14" fill="#fef3c7" /><path class="candle" d="M99 62 Q95 68 99 71 Q103 68 99 62 Z" fill="#fbbf24" />
                <circle v-for="n in 5" :key="`d${n}`" class="dust" :cx="30 + n * 30" cy="100" r="1.5" fill="#fde68a" :style="{ animationDelay: `${n * 0.8}s` }" />
              </g>
              <g v-else-if="kind(room.name) === 'kitchen'">
                <rect x="10" y="60" width="180" height="50" fill="#57534e" /><rect x="10" y="56" width="180" height="6" fill="#a8a29e" />
                <rect x="70" y="40" width="60" height="20" rx="3" fill="#1c1917" />
                <path d="M84 40 L86 28 L114 28 L116 40 Z" fill="#475569" />
                <path v-for="n in 3" :key="n" class="steam" :d="`M${88 + n * 7} 26 q-4 -6 0 -12 q4 -6 0 -12`" fill="none" stroke="rgb(255 255 255 / 0.55)" stroke-width="3" stroke-linecap="round" :style="{ animationDelay: `${n * 0.5}s` }" />
                <line x1="20" y1="12" x2="180" y2="12" stroke="#78716c" stroke-width="3" />
                <g v-for="n in 3" :key="`p${n}`" class="hang" :style="{ animationDelay: `${n * 0.4}s` }"><line :x1="20 + n * 14" y1="12" :x2="20 + n * 14" y2="22" stroke="#78716c" stroke-width="2" /><circle :cx="20 + n * 14" cy="28" r="6" fill="#b45309" /></g>
                <rect x="150" y="20" width="26" height="30" rx="3" fill="#fef3c7" /><circle class="clockhand" cx="163" cy="35" r="1" fill="#1c1917" />
              </g>
              <g v-else-if="kind(room.name) === 'conservatory'">
                <rect x="0" y="0" width="200" height="120" fill="#052e16" />
                <g stroke="#86efac" stroke-width="1.5" opacity="0.35"><line v-for="n in 6" :key="n" :x1="n * 33" y1="0" :x2="n * 33" y2="120" /><line x1="0" y1="40" x2="200" y2="40" /></g>
                <line v-for="n in 12" :key="`r${n}`" class="rain" :x1="n * 17" y1="-10" :x2="n * 17 - 4" y2="0" stroke="#93c5fd" stroke-width="1.5" :style="{ animationDelay: `${(n % 5) * 0.25}s` }" />
                <g v-for="n in 4" :key="`f${n}`" class="sway" :style="{ animationDelay: `${n * 0.5}s` }">
                  <rect :x="20 + n * 38" y="92" width="22" height="18" rx="3" fill="#9a3412" />
                  <path :d="`M${31 + n * 38} 92 Q${16 + n * 38} 66 ${24 + n * 38} 56 M${31 + n * 38} 92 Q${46 + n * 38} 66 ${38 + n * 38} 52 M${31 + n * 38} 92 L${31 + n * 38} 48`" fill="none" stroke="#22c55e" stroke-width="5" stroke-linecap="round" />
                </g>
              </g>
              <g v-else-if="kind(room.name) === 'dining'">
                <rect x="30" y="58" width="140" height="40" rx="8" fill="#78350f" />
                <circle v-for="n in 5" :key="n" :cx="42 + n * 22" cy="78" r="6" fill="#f8fafc" />
                <g class="chandelier"><line x1="100" y1="0" x2="100" y2="22" stroke="#a16207" stroke-width="2" /><path d="M76 24 Q100 40 124 24" fill="none" stroke="#facc15" stroke-width="3" />
                  <path v-for="n in 3" :key="`c${n}`" class="candle" :d="`M${76 + (n - 1) * 24} 14 Q${73 + (n - 1) * 24} 20 ${76 + (n - 1) * 24} 23 Q${79 + (n - 1) * 24} 20 ${76 + (n - 1) * 24} 14 Z`" fill="#fbbf24" :style="{ animationDelay: `${n * 0.15}s` }" /></g>
              </g>
            </svg>
            <!-- fog over a room not searched yet -->
            <span v-if="!searched.includes(room.id)" class="fog absolute inset-0" aria-hidden="true"><span class="cloud c1" /><span class="cloud c2" /><span class="cloud c3" /></span>
            <span class="plaque relative">{{ room.name }}</span>
            <span class="status relative">{{ searched.includes(room.id) ? `✔ ${clues(room.id)} clue${clues(room.id) === 1 ? '' : 's'}` : '☁️ Click to search' }}</span>
            <span v-if="here === room.id" class="pin absolute right-3 bottom-2 flex flex-col items-center" aria-hidden="true">
              <AvatarFigure :avatar="avatar" :size="30" /><span class="text-[0.65rem] font-bold bg-night/80 rounded px-1">YOU</span>
            </span>
          </button>
        </div>
      </template>

      <!-- the hall in the middle: staircase, rug, ticking clock, front door -->
      <div class="hall relative flex flex-col items-center justify-between py-3" style="grid-column: 2; grid-row: 1" aria-hidden="true">
        <span class="stairs" />
        <span class="clock"><span class="pendulum" /></span>
        <span class="rug" />
        <span class="entrance">ENTRANCE</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.roof { width: 70%; height: 2.2rem; position: relative; background: linear-gradient(#1e1b4b, #312e81); clip-path: polygon(8% 100%, 50% 0, 92% 100%); }
.moon { position: absolute; right: 18%; top: 0.3rem; width: 0.9rem; height: 0.9rem; border-radius: 99px; background: #fef9c3; box-shadow: 0 0 12px #fef9c3; }
.plan { grid-template-columns: 1fr minmax(5rem, 0.45fr) 1fr; border: 8px solid #3f2a1d; border-radius: 6px; background: #3f2a1d; box-shadow: 0 0 0 2px #a16207, 0 18px 40px rgb(0 0 0 / 0.5); }
.room {
  min-height: 9.5rem; padding: 0.6rem 0.8rem; display: flex; flex-direction: column; justify-content: flex-start; gap: 0.1rem;
  border: 4px solid #3f2a1d; background: #1c1917; transition: filter 200ms, box-shadow 200ms;
}
.room:not(:disabled):hover { filter: brightness(1.2); box-shadow: inset 0 0 0 3px var(--accent); }
.room.here { box-shadow: inset 0 0 0 3px var(--accent), inset 0 0 30px color-mix(in srgb, var(--accent) 40%, transparent); }
.room:disabled { cursor: default; opacity: 1; }
/* a door gap in the wall, facing the hall */
.door-right::after, .door-left::after { content: ''; position: absolute; top: 40%; width: 6px; height: 2.2rem; background: #a16207; }
.door-right::after { right: -4px; } .door-left::after { left: -4px; }
.scene { opacity: 0.55; transition: opacity 600ms; }
.open .scene { opacity: 0.95; }
.plaque { align-self: flex-start; background: rgb(15 10 30 / 0.85); border: 1px solid #a16207; border-radius: 6px; padding: 0.1rem 0.5rem; font-family: var(--font-display); font-weight: 800; font-size: 1.05rem; }
.status { align-self: flex-start; background: rgb(15 10 30 / 0.75); border-radius: 6px; padding: 0 0.45rem; font-size: 0.8rem; }

.fog { background: linear-gradient(135deg, rgb(203 213 225 / 0.35), rgb(148 163 184 / 0.15)); backdrop-filter: blur(1.5px); }
.cloud { position: absolute; width: 60%; height: 45%; border-radius: 99px; background: rgb(226 232 240 / 0.35); filter: blur(10px); animation: drift 9s ease-in-out infinite alternate; }
.c1 { top: 10%; left: -10%; } .c2 { top: 45%; left: 40%; animation-duration: 12s; } .c3 { top: 65%; left: -5%; animation-duration: 7s; }
@keyframes drift { to { transform: translateX(45%); } }

.hall { background: repeating-linear-gradient(90deg, #44281a 0 10px, #4a2d1d 10px 20px); border: 4px solid #3f2a1d; }
.stairs { width: 70%; height: 3.5rem; background: repeating-linear-gradient(#78350f 0 6px, #a16207 6px 9px); border-radius: 3px; }
.clock { position: relative; width: 1.6rem; height: 3rem; border-radius: 0.8rem 0.8rem 3px 3px; background: #451a03; border: 2px solid #a16207; overflow: hidden; }
.pendulum { position: absolute; left: 50%; top: 0.6rem; width: 2px; height: 1.8rem; background: #facc15; transform-origin: top; animation: tick 2s ease-in-out infinite; }
.pendulum::after { content: ''; position: absolute; bottom: -3px; left: -3px; width: 8px; height: 8px; border-radius: 99px; background: #facc15; }
@keyframes tick { 0%, 100% { transform: rotate(18deg); } 50% { transform: rotate(-18deg); } }
.rug { width: 60%; height: 3rem; border-radius: 6px; background: radial-gradient(#b91c1c, #7f1d1d); border: 2px dashed #fbbf24; }
.entrance { font-size: 0.6rem; font-weight: 800; letter-spacing: 0.15em; color: #fbbf24; border-top: 4px solid #a16207; padding-top: 2px; }

svg * { transform-box: fill-box; transform-origin: center; }
.candle { animation: flicker 0.3s ease-in-out infinite alternate; transform-origin: bottom center; }
@keyframes flicker { to { transform: scale(0.85, 1.2); opacity: 0.8; } }
.wiggle { animation: wiggle 2.5s ease-in-out infinite; transform-origin: bottom center; }
@keyframes wiggle { 0%, 70%, 100% { transform: rotate(0); } 80% { transform: rotate(-10deg) translateY(-3px); } 90% { transform: rotate(6deg); } }
.dust { animation: dust 4s linear infinite; opacity: 0; }
@keyframes dust { 20% { opacity: 0.9; } 100% { opacity: 0; transform: translate(10px, -70px); } }
.steam { animation: steam 1.8s ease-in infinite; opacity: 0; }
@keyframes steam { 20% { opacity: 1; } 100% { opacity: 0; transform: translateY(-12px); } }
.hang { animation: hang 2s ease-in-out infinite; transform-origin: top center; }
@keyframes hang { 50% { transform: rotate(10deg); } }
.rain { animation: rain 0.9s linear infinite; }
@keyframes rain { to { transform: translate(-25px, 130px); } }
.sway { animation: sway 3s ease-in-out infinite; transform-origin: bottom center; }
@keyframes sway { 50% { transform: rotate(4deg); } }
.chandelier { animation: swing 3.5s ease-in-out infinite; transform-origin: top center; }
@keyframes swing { 50% { transform: rotate(5deg); } }
.pin { animation: pin 0.9s ease-in-out infinite; }
@keyframes pin { 50% { transform: translateY(-5px); } }
@media (max-width: 640px) { .room { min-height: 7.5rem; } .plaque { font-size: 0.85rem; } }
</style>
