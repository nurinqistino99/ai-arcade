<script setup lang="ts">
import { foodPicture } from '~/utils/kitchen'

// A real-looking fridge: the door swings open, a cold light comes on, and the food sits on glass shelves.
// Tap a food to put it in (or take it out of) your list. Food you typed yourself gets its own shelf.
// Decoration around the list: the kitchen still checks the list itself.
const props = defineProps<{ items: string[]; chosen: string[] }>()
const emit = defineEmits<{ toggle: [item: string] }>()
const typed = computed(() => props.chosen.filter(item => !props.items.includes(item)))
const shelves = computed(() => [props.items.slice(0, 4), props.items.slice(4, 7), props.items.slice(7)])
</script>

<template>
  <div class="fridge-wrap mx-auto w-full max-w-xl">
    <div class="fridge relative rounded-[1.6rem] p-3 pt-0">
      <!-- the freezer at the top, with its handle -->
      <div class="freezer relative h-12 rounded-t-[1.3rem] -mx-3 mb-2 flex items-center justify-between px-5" aria-hidden="true">
        <span class="text-xs font-bold tracking-widest text-slate-500">FRIDGE WARS</span>
        <span class="handle-h" />
      </div>
      <!-- inside: the light, the glass shelves and the food -->
      <div class="inside relative rounded-xl overflow-hidden p-3 pb-2">
        <span class="lamp" aria-hidden="true" />
        <span v-for="n in 6" :key="n" class="frost" aria-hidden="true" :style="{ left: `${n * 15}%`, animationDelay: `${-n * 1.3}s` }" />
        <div v-for="(shelf, index) in shelves" :key="index" class="shelf relative flex flex-wrap justify-center gap-2 pb-2 mb-2">
          <button v-for="item in shelf" :key="item" type="button" class="food" :aria-pressed="chosen.includes(item)"
                  :style="{ animationDelay: `${300 + (index * 4 + shelf.indexOf(item)) * 70}ms` }" @click="emit('toggle', item)">
            <span v-if="foodPicture(item) === 'tofu'" class="tofu" aria-hidden="true" />
            <span v-else class="pic" aria-hidden="true">{{ foodPicture(item) }}</span>
            <span class="name capitalize">{{ item }}</span>
            <span v-if="chosen.includes(item)" class="tick" aria-hidden="true">✓</span>
          </button>
        </div>
        <div v-if="typed.length" class="shelf relative flex flex-wrap justify-center gap-2 pb-2">
          <button v-for="item in typed" :key="item" type="button" class="food" aria-pressed="true" :aria-label="`${item}: take it out`" @click="emit('toggle', item)">
            <span v-if="foodPicture(item) === 'tofu'" class="tofu" aria-hidden="true" />
            <span v-else class="pic" aria-hidden="true">{{ foodPicture(item) }}</span>
            <span class="name">{{ item }}</span>
            <span class="tick" aria-hidden="true">✓</span>
          </button>
        </div>
      </div>
      <span class="handle-v" aria-hidden="true" />
      <!-- the door, swinging open when the page opens -->
      <div class="door" aria-hidden="true"><span class="handle-v left-auto right-3" /></div>
    </div>
    <div class="flex justify-between px-6" aria-hidden="true"><span class="foot" /><span class="foot" /></div>
  </div>
</template>

<style scoped>
.fridge-wrap { perspective: 1200px; }
.fridge {
  background: linear-gradient(90deg, #cbd5e1, #f1f5f9 30%, #e2e8f0 70%, #94a3b8);
  box-shadow: 0 20px 40px rgb(0 0 0 / 0.45), inset 0 0 0 2px rgb(255 255 255 / 0.5);
}
.freezer { background: linear-gradient(90deg, #cbd5e1, #f8fafc 35%, #e2e8f0); border-bottom: 3px solid #94a3b8; }
.handle-h { width: 5rem; height: 0.55rem; border-radius: 99px; background: linear-gradient(#e2e8f0, #64748b); box-shadow: 0 2px 3px rgb(0 0 0 / 0.3); }
.handle-v { position: absolute; top: 4.5rem; left: 0.35rem; width: 0.45rem; height: 6rem; border-radius: 99px; background: linear-gradient(90deg, #e2e8f0, #64748b); }
.inside {
  background: linear-gradient(#e0f2fe, #bae6fd 60%, #7dd3fc);
  box-shadow: inset 0 0 25px rgb(14 165 233 / 0.45);
}
.lamp {
  position: absolute; top: 0; left: 50%; width: 70%; height: 60%; transform: translateX(-50%);
  background: radial-gradient(ellipse at 50% 0%, rgb(255 255 255 / 0.9), transparent 70%); animation: lamp 4s ease-in-out infinite;
}
@keyframes lamp { 50% { opacity: 0.75; } }
.frost { position: absolute; top: -10%; width: 3px; height: 3px; border-radius: 99px; background: white; opacity: 0.8; animation: frost 7s linear infinite; }
@keyframes frost { to { transform: translate(14px, 26rem); } }
.shelf { border-bottom: 5px solid rgb(255 255 255 / 0.75); box-shadow: 0 6px 6px -4px rgb(2 132 199 / 0.35); }
.food {
  position: relative; display: flex; flex-direction: column; align-items: center; justify-content: flex-end;
  width: 5.2rem; min-height: 5.4rem; padding: 0.3rem; border-radius: 0.9rem; color: #0b1026;
  background: rgb(255 255 255 / 0.55); border: 2px solid transparent; transition: transform 150ms, background-color 150ms;
  animation: slide-in 450ms cubic-bezier(.2, 1.4, .5, 1) both;
}
.food:hover { transform: translateY(-3px); background: rgb(255 255 255 / 0.85); }
.food[aria-pressed="true"] { background: #fff7ed; border-color: var(--accent); box-shadow: 0 0 14px var(--accent); }
.food[aria-pressed="true"] .pic, .food[aria-pressed="true"] .tofu { animation: jiggle 1.2s ease-in-out infinite; }
.pic { font-size: 2.3rem; line-height: 1; filter: drop-shadow(0 3px 2px rgb(0 0 0 / 0.25)); }
.tofu { width: 2.1rem; height: 1.6rem; margin: 0.35rem 0; border-radius: 0.35rem; background: linear-gradient(135deg, #fffef5, #f1ead2); box-shadow: inset -4px -4px 0 #e6dcbc, 0 3px 3px rgb(0 0 0 / 0.2); }
.name { font-size: 0.78rem; font-weight: 700; line-height: 1.1; margin-top: 0.2rem; text-align: center; overflow-wrap: anywhere; }
.tick { position: absolute; top: -0.4rem; right: -0.4rem; width: 1.4rem; height: 1.4rem; border-radius: 99px; background: var(--accent); color: #0b1026; font-weight: 800; font-size: 0.8rem; display: flex; align-items: center; justify-content: center; }
.door {
  position: absolute; inset: 3.5rem 0 0 0; border-radius: 0 0 1.6rem 1.6rem; transform-origin: right center;
  background: linear-gradient(90deg, #94a3b8, #f1f5f9 40%, #cbd5e1); box-shadow: inset 0 0 0 2px rgb(255 255 255 / 0.5);
  transform: rotateY(-105deg); opacity: 0; /* open when motion is off */
  animation: door-open 1.1s 200ms ease-in-out both; pointer-events: none; backface-visibility: hidden;
}
@keyframes door-open { from { transform: rotateY(0); opacity: 1; } 85% { opacity: 1; } }
.foot { width: 1.6rem; height: 0.5rem; border-radius: 0 0 0.4rem 0.4rem; background: #475569; }
@keyframes slide-in { from { opacity: 0; transform: translateX(-1.2rem) scale(0.8); } }
@keyframes jiggle { 25% { transform: rotate(-8deg); } 75% { transform: rotate(8deg); } }
</style>
