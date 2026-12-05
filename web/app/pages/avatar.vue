<script setup lang="ts">
import { AVATAR_PARTS, DEFAULT_AVATAR, randomAvatar, type Avatar, type AvatarPart } from '~/utils/avatar'

// Avatar Studio. The avatar is saved in this browser only (the decision in docs/FRONTEND_DECISIONS.md),
// and the page says so. Nothing is sent to the server.
const { avatar, save } = useAvatar()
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
function rotate(event: KeyboardEvent) {
  if (event.key === 'ArrowLeft') turn.value -= 1
  if (event.key === 'ArrowRight') turn.value += 1
}
</script>

<template>
  <section class="py-4">
    <h1 class="glow-title text-cyan font-display text-4xl sm:text-5xl font-extrabold text-center mb-6">Avatar Studio</h1>
    <div class="grid gap-6 md:grid-cols-[1fr_1.4fr]">
      <div class="glass p-6 flex flex-col items-center gap-4">
        <!-- The turntable: arrow keys (or the buttons) turn the avatar. -->
        <div tabindex="0" role="img" :aria-label="`Your avatar, turned ${(turn * 30) % 360} degrees. Use the left and right arrow keys to turn it.`"
             class="relative w-56 h-64 flex items-end justify-center" style="perspective: 600px" @keydown="rotate">
          <div aria-hidden="true" class="absolute bottom-0 w-56 h-12 rounded-[50%] border-4 border-cyan"
               style="box-shadow: 0 0 30px var(--color-cyan), inset 0 0 20px var(--color-purple)" />
          <div class="relative mb-5 transition-transform duration-300" :style="{ transform: `rotateY(${turn * 30}deg)` }">
            <AvatarFigure :avatar="draft" :size="160" />
          </div>
        </div>
        <div class="flex gap-2">
          <button class="btn btn-quiet" aria-label="Turn left" @click="turn -= 1">⟲</button>
          <button class="btn btn-quiet" aria-label="Turn right" @click="turn += 1">⟳</button>
        </div>
        <div class="flex flex-wrap justify-center gap-2">
          <button class="btn btn-quiet" @click="draft = randomAvatar(); saved = ''">🎲 Randomise</button>
          <button class="btn btn-quiet" @click="draft = { ...DEFAULT_AVATAR }; saved = ''">Reset</button>
          <button class="btn" @click="keepIt">Save</button>
        </div>
        <p v-if="saved === 'yes'" role="status"><StatusBadge kind="ok">Saved</StatusBadge></p>
        <p v-if="saved === 'no'" role="status"><StatusBadge kind="warn">This browser would not save it</StatusBadge></p>
        <p class="hint text-center">ℹ Your avatar is saved on this device only. On another computer or browser you will see the default avatar.</p>
      </div>

      <div class="glass p-5">
        <div class="flex flex-wrap gap-2 mb-4" role="tablist" aria-label="Avatar parts">
          <button v-for="item in TABS" :key="item.id" role="tab" class="btn" :class="{ 'btn-quiet': tab !== item.id }"
                  :aria-selected="tab === item.id" @click="tab = item.id">{{ item.label }}</button>
        </div>
        <div class="grid grid-cols-2 sm:grid-cols-3 gap-3" role="tabpanel">
          <button v-for="option in AVATAR_PARTS[tab]" :key="option.id" class="card card-pick flex flex-col items-center gap-2 p-3"
                  :aria-selected="draft[tab] === option.id" :aria-pressed="draft[tab] === option.id" @click="pick(option.id)">
            <AvatarFigure :avatar="{ ...draft, [tab]: option.id }" :size="64" />
            <span class="font-bold">{{ draft[tab] === option.id ? '✔ ' : '' }}{{ option.label }}</span>
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
