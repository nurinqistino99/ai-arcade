<script setup lang="ts">
import { AVATAR_PARTS, DEFAULT_AVATAR, randomAvatar, type Avatar, type AvatarPart } from '~/utils/avatar'

// Avatar Studio. The avatar is saved in this browser only (the decision in docs/FRONTEND_DECISIONS.md),
// and the page says so. Nothing is sent to the server.
const { avatar, save } = useAvatar()
const { me } = useSession()
const { play } = useSound()
const draft = ref<Avatar>({ ...avatar.value })
const tab = ref<AvatarPart>('body')
const turn = ref(0) // the turntable angle, in steps of 30 degrees
const saved = ref<'' | 'yes' | 'no'>('')
const TABS: { id: AvatarPart; label: string }[] = [
  { id: 'body', label: 'Body colour' }, { id: 'hair', label: 'Hair' }, { id: 'outfit', label: 'Outfit' },
  { id: 'accessory', label: 'Accessory' }, { id: 'expression', label: 'Expression' },
]

function pick(id: string) {
  draft.value = { ...draft.value, [tab.value]: id }
  saved.value = ''
  play('click')
}
function keepIt() {
  saved.value = save(draft.value) ? 'yes' : 'no'
  if (saved.value === 'yes') play('chime')
}
const optionLabel = (part: AvatarPart) => AVATAR_PARTS[part].find(option => option.id === draft.value[part])?.label ?? ''
function rotate(event: KeyboardEvent) {
  if (event.key === 'ArrowLeft') turn.value -= 1
  if (event.key === 'ArrowRight') turn.value += 1
}
</script>

<template>
  <section class="py-4">
    <h1 class="glow-title text-cyan font-display text-4xl sm:text-5xl font-extrabold text-center mb-6">Avatar Studio</h1>
    <div class="grid gap-5 lg:grid-cols-[1.2fr_1.3fr_0.9fr]">
      <!-- left: the categories and their items -->
      <div class="glass p-5 order-2 lg:order-1">
        <div class="flex flex-wrap gap-2 mb-4" role="tablist" aria-label="Avatar parts">
          <button v-for="item in TABS" :key="item.id" role="tab" class="btn" :class="{ 'btn-quiet': tab !== item.id }"
                  :aria-selected="tab === item.id" @click="tab = item.id">{{ item.label }}</button>
        </div>
        <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-2 xl:grid-cols-3 gap-3" role="tabpanel">
          <button v-for="option in AVATAR_PARTS[tab]" :key="option.id" class="card card-pick flex flex-col items-center gap-2 p-3"
                  :aria-selected="draft[tab] === option.id" :aria-pressed="draft[tab] === option.id" @click="pick(option.id)">
            <AvatarFigure :avatar="{ ...draft, [tab]: option.id }" :size="56" />
            <span class="font-bold text-sm">{{ draft[tab] === option.id ? '✔ ' : '' }}{{ option.label }}</span>
          </button>
        </div>
      </div>

      <!-- centre: the big preview on its glowing platform -->
      <div class="glass p-6 flex flex-col items-center justify-center gap-4 order-1 lg:order-2 studio-light">
        <div tabindex="0" role="img" :aria-label="`Your avatar, turned ${(((turn * 30) % 360) + 360) % 360} degrees. Use the left and right arrow keys to turn it.`"
             class="relative w-64 h-80 flex items-end justify-center" style="perspective: 600px" @keydown="rotate">
          <div aria-hidden="true" class="absolute bottom-0 w-64 h-14 rounded-[50%] border-4 border-cyan"
               style="box-shadow: 0 0 34px var(--color-cyan), inset 0 0 24px var(--color-purple)" />
          <div class="relative mb-6 transition-transform duration-300" :style="{ transform: `rotateY(${turn * 30}deg)` }">
            <div class="float"><AvatarFigure :avatar="draft" :size="190" /></div>
          </div>
        </div>
        <div class="flex gap-2">
          <button class="btn btn-quiet" aria-label="Turn left" @click="turn -= 1">⟲ Turn</button>
          <button class="btn btn-quiet" aria-label="Turn right" @click="turn += 1">Turn ⟳</button>
        </div>
      </div>

      <!-- right: who you are, what you picked, save -->
      <div class="glass p-5 flex flex-col gap-3 order-3">
        <h2 class="font-display text-2xl font-bold">Player</h2>
        <p><strong>{{ me?.username }}</strong><br><span class="text-cyan">{{ me?.game_id }}</span></p>
        <h3 class="font-bold">Selected</h3>
        <dl class="grid grid-cols-2 gap-x-2 text-sm">
          <template v-for="item in TABS" :key="item.id"><dt class="hint">{{ item.label }}</dt><dd class="font-bold">{{ optionLabel(item.id) }}</dd></template>
        </dl>
        <button class="btn btn-lg" @click="keepIt">Save</button>
        <div class="flex gap-2">
          <button class="btn btn-quiet flex-1" @click="draft = randomAvatar(); saved = ''">🎲 Random</button>
          <button class="btn btn-quiet flex-1" @click="draft = { ...DEFAULT_AVATAR }; saved = ''">Reset</button>
        </div>
        <p v-if="saved === 'yes'" role="status"><StatusBadge kind="ok">Saved</StatusBadge></p>
        <p v-if="saved === 'no'" role="status"><StatusBadge kind="warn">This browser would not save it</StatusBadge></p>
        <p class="hint">ℹ Saved on this device only: the server has no avatar storage yet, so on another computer or browser you will see the default avatar.</p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.studio-light { background-image: radial-gradient(ellipse at 50% 0%, rgb(34 211 238 / 0.25), transparent 60%); }
</style>
