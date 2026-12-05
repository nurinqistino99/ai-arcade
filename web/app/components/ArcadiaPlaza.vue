<script setup lang="ts">
import type { GameName, Health } from '~/types'
import { PORTAL_SPOTS, START, nearestPortal, step } from '~/utils/plaza'

// Arcadia World: a neon plaza drawn with CSS 3D (a tilted glowing floor, a skyline and three portals).
// The avatar walks with the arrow keys or A/D, or walks to where you click; standing at a portal lights it up
// and Enter goes in. Decoration only: the games and their rules are on the server.
const props = defineProps<{ health: Health | null }>()
const emit = defineEmits<{ recheck: [] }>()
const { avatar } = useAvatar()
const { play } = useSound()
const x = ref(START)
const facingLeft = ref(false)
const here = computed(() => nearestPortal(x.value))
const game = (id: GameName) => GAMES.find(item => item.id === id)!
const running = (id: GameName) => !props.health || props.health[id] === 'up'

function walk(direction: -1 | 1) {
  facingLeft.value = direction < 0
  x.value = step(x.value, direction)
}
function walkTo(target: number) {
  facingLeft.value = target < x.value
  x.value = Math.min(100, Math.max(0, target))
}
function floorClick(event: MouseEvent) {
  const box = (event.currentTarget as HTMLElement).getBoundingClientRect()
  walkTo(((event.clientX - box.left) / box.width) * 100)
}
function enter(id: GameName | null) {
  if (!id || !running(id)) return
  play('whoosh')
  navigateTo(`/games/${id}`)
}
function onKey(event: KeyboardEvent) {
  const key = event.key.toLowerCase()
  if (key === 'arrowleft' || key === 'a') walk(-1)
  else if (key === 'arrowright' || key === 'd') walk(1)
  else if (key === 'enter' || key === ' ') enter(here.value)
  else return
  event.preventDefault()
}
watch(here, (id) => { if (id) play('click') })
</script>

<template>
  <div class="plaza relative rounded-3xl overflow-hidden border border-purple/50 select-none" tabindex="0" role="application"
       aria-label="Arcadia World plaza. Use the left and right arrow keys to walk, and Enter to go through a portal."
       aria-describedby="plaza-help" @keydown="onKey">
    <!-- the sky, the far city and the floating particles -->
    <div aria-hidden="true" class="absolute inset-0 sky" />
    <div aria-hidden="true" class="absolute inset-x-0 top-[18%] h-[22%] flex items-end justify-around opacity-60">
      <span v-for="n in 14" :key="n" class="tower" :style="{ height: `${30 + ((n * 37) % 70)}%`, width: `${4 + (n % 3) * 2}%` }" />
    </div>
    <span v-for="n in 18" :key="`p${n}`" aria-hidden="true" class="particle float"
          :style="{ left: `${(n * 53) % 100}%`, top: `${5 + (n * 29) % 50}%`, animationDelay: `${-n * 0.7}s` }" />

    <!-- the glowing floor, tilted away in 3D; click it to walk there -->
    <div class="absolute inset-x-0 bottom-0 h-[52%] floor-wrap" @click="floorClick">
      <div aria-hidden="true" class="floor" />
    </div>

    <!-- the three portals -->
    <button v-for="spot in PORTAL_SPOTS" :key="spot.game" type="button" :data-game="spot.game"
            class="portal absolute bottom-[28%] -translate-x-1/2 flex flex-col items-center"
            :class="{ 'portal-on': here === spot.game }" :style="{ left: `${spot.x}%` }"
            :aria-label="`${game(spot.game).title}: walk to this portal`" @click.stop="walkTo(spot.x)">
      <span class="arch" aria-hidden="true"><span class="text-4xl sm:text-5xl float">{{ game(spot.game).icon }}</span></span>
      <span class="font-display font-extrabold text-accent text-sm sm:text-lg mt-1 whitespace-nowrap glow-title">{{ game(spot.game).title }}</span>
    </button>

    <!-- the player -->
    <div aria-hidden="true" class="absolute bottom-[6%] -translate-x-1/2 transition-[left] duration-300 ease-out" :style="{ left: `${x}%` }">
      <div class="float" :style="{ transform: facingLeft ? 'scaleX(-1)' : '' }"><AvatarFigure :avatar="avatar" :size="64" /></div>
      <div class="mx-auto -mt-2 w-14 h-3 rounded-[50%] bg-cyan/40 blur-[2px]" />
    </div>

    <!-- the card of the portal you stand at -->
    <div class="absolute top-3 left-1/2 -translate-x-1/2 w-[min(92%,30rem)]" aria-live="polite">
      <div v-if="here" class="glass p-3 text-center" :data-game="here">
        <p class="font-display text-xl font-extrabold text-accent">{{ game(here).icon }} {{ game(here).title }}</p>
        <p class="text-sm">{{ game(here).line }}</p>
        <button v-if="running(here)" class="btn btn-game mt-2" @click="enter(here)">{{ game(here).button }}</button>
        <button v-else class="btn btn-quiet mt-2" @click="emit('recheck')">Closed right now: check again</button>
      </div>
      <p v-else class="glass px-3 py-2 text-center text-sm">Walk to a portal to see what is inside.</p>
    </div>

    <div class="absolute bottom-2 right-2 flex gap-2">
      <button class="btn btn-quiet px-3" aria-label="Walk left" @click="walk(-1)">◀</button>
      <button class="btn btn-quiet px-3" aria-label="Walk right" @click="walk(1)">▶</button>
    </div>
    <p id="plaza-help" class="absolute bottom-3 left-3 hint hidden sm:block">← → or A D to walk · Enter to go in · or click</p>
  </div>
</template>

<style scoped>
.plaza { height: 34rem; background: #070b1f; }
.sky {
  background:
    radial-gradient(ellipse 60% 40% at 50% 0%, rgb(124 58 237 / 0.55), transparent 70%),
    radial-gradient(ellipse 40% 30% at 15% 30%, rgb(34 211 238 / 0.18), transparent 70%),
    radial-gradient(ellipse 40% 30% at 85% 30%, rgb(232 121 249 / 0.18), transparent 70%),
    linear-gradient(#0b1026, #120b2e 55%, #070b1f);
}
.tower {
  display: block;
  background: linear-gradient(#1e1b4b, #0b1026);
  border-top: 2px solid rgb(34 211 238 / 0.6);
  box-shadow: 0 0 12px rgb(124 58 237 / 0.5);
}
.particle { position: absolute; width: 4px; height: 4px; border-radius: 999px; background: var(--color-cyan); box-shadow: 0 0 8px var(--color-cyan); opacity: 0.7; }
.floor-wrap { perspective: 420px; perspective-origin: 50% 0%; cursor: pointer; }
.floor {
  position: absolute; inset: 0 -40% -20%;
  transform: rotateX(62deg); transform-origin: 50% 0%;
  background:
    linear-gradient(rgb(34 211 238 / 0.55) 2px, transparent 2px) 0 0 / 60px 60px,
    linear-gradient(90deg, rgb(232 121 249 / 0.45) 2px, transparent 2px) 0 0 / 60px 60px,
    radial-gradient(ellipse at 50% 0%, rgb(124 58 237 / 0.6), #070b1f 70%);
  animation: glide 4s linear infinite;
}
@keyframes glide { to { background-position: 0 60px, 0 0, 0 0; } }
.arch {
  display: flex; align-items: center; justify-content: center;
  width: clamp(4.5rem, 12vw, 8rem); height: clamp(6rem, 16vw, 10.5rem);
  border-radius: 999px 999px 0.75rem 0.75rem;
  border: 4px solid var(--accent);
  background: radial-gradient(circle at 50% 60%, color-mix(in srgb, var(--accent) 35%, transparent), transparent 70%);
  box-shadow: 0 0 22px color-mix(in srgb, var(--accent) 60%, transparent), inset 0 0 22px color-mix(in srgb, var(--accent) 40%, transparent);
  transition: transform 250ms, box-shadow 250ms;
}
.portal-on .arch { transform: scale(1.12); box-shadow: 0 0 50px var(--accent), inset 0 0 40px var(--accent); }
@media (max-width: 640px) { .plaza { height: 30rem; } }
</style>
