<script setup lang="ts">
import { foodPicture } from '~/utils/kitchen'

// While the order cooks: your own avatar in a chef's hat stirs a bubbling pot, and your food flies in.
// Decoration only: the page shows the kitchen's real progress lines next to it.
const props = defineProps<{ items: string[]; line?: string }>()
const { avatar } = useAvatar()
const flying = computed(() => props.items.slice(0, 6).map(foodPicture).map(picture => picture === 'tofu' ? '⬜' : picture))
</script>

<template>
  <div class="cook relative mx-auto h-64 w-full max-w-md" aria-hidden="true">
    <!-- the cook: your avatar, a chef's hat on top, swaying as they stir -->
    <div class="chef absolute left-[8%] bottom-6">
      <svg class="hat absolute -top-3 left-1/2 -translate-x-1/2 z-10" width="70" height="50" viewBox="0 0 70 50">
        <rect x="14" y="30" width="42" height="16" rx="3" fill="white" stroke="#e2e8f0" stroke-width="2" />
        <circle cx="20" cy="22" r="12" fill="white" /><circle cx="35" cy="15" r="14" fill="white" /><circle cx="50" cy="22" r="12" fill="white" />
      </svg>
      <AvatarFigure :avatar="avatar" :size="104" />
    </div>
    <!-- the spoon, stirring round and round -->
    <svg class="spoon absolute left-[44%] bottom-[5.5rem]" width="22" height="90" viewBox="0 0 22 90">
      <rect x="9" y="0" width="5" height="70" rx="2.5" fill="#a16207" /><ellipse cx="11.5" cy="76" rx="9" ry="12" fill="#a16207" />
    </svg>
    <!-- the pot with soup bubbling, steam rising and flames under it -->
    <div class="absolute right-[8%] bottom-6 w-44">
      <span v-for="(picture, index) in flying" :key="index" class="toss absolute text-3xl" :style="{ left: `${10 + index * 12}%`, animationDelay: `${index * 0.55}s` }">{{ picture }}</span>
      <span v-for="n in 3" :key="`s${n}`" class="steam absolute" :style="{ left: `${20 + n * 18}%`, animationDelay: `${n * 0.6}s` }" />
      <svg viewBox="0 0 160 110" class="w-full">
        <ellipse cx="80" cy="30" rx="70" ry="12" fill="#f97316" />
        <circle class="bubble b1" cx="55" cy="30" r="6" fill="#fdba74" /><circle class="bubble b2" cx="90" cy="28" r="5" fill="#fdba74" /><circle class="bubble b3" cx="112" cy="32" r="4" fill="#fdba74" />
        <path d="M10 30 L18 92 Q20 100 30 100 L130 100 Q140 100 142 92 L150 30 Z" fill="#475569" />
        <ellipse cx="80" cy="30" rx="72" ry="13" fill="none" stroke="#94a3b8" stroke-width="5" />
        <rect x="0" y="42" width="16" height="8" rx="4" fill="#1e293b" /><rect x="144" y="42" width="16" height="8" rx="4" fill="#1e293b" />
      </svg>
      <div class="flames flex justify-center gap-1 -mt-1"><span v-for="n in 5" :key="n" class="flame" :style="{ animationDelay: `${n * 0.09}s` }" /></div>
    </div>
    <p v-if="line" class="absolute top-0 inset-x-0 mx-auto w-fit max-w-[90%] bubble-text rounded-2xl px-4 py-2 text-sm font-bold">{{ line }}</p>
  </div>
</template>

<style scoped>
.chef { animation: sway 1.2s ease-in-out infinite; transform-origin: bottom center; }
@keyframes sway { 50% { transform: rotate(4deg) translateX(4px); } }
.hat { animation: hat 1.2s ease-in-out infinite; }
@keyframes hat { 50% { transform: translateX(-50%) translateY(-3px) rotate(-4deg); } }
.spoon { transform-origin: 50% 0%; animation: stir 1.2s linear infinite; }
@keyframes stir { 0% { transform: translateX(0) rotate(-18deg); } 50% { transform: translateX(50px) rotate(18deg); } 100% { transform: translateX(0) rotate(-18deg); } }
.bubble { transform-box: fill-box; transform-origin: center; animation: bubble 1.4s ease-in-out infinite; }
.b2 { animation-delay: 0.4s; } .b3 { animation-delay: 0.8s; }
@keyframes bubble { 50% { transform: scale(1.5) translateY(-3px); opacity: 0.6; } }
.steam { bottom: 75%; width: 14px; height: 30px; border-radius: 99px; background: rgb(255 255 255 / 0.35); filter: blur(4px); animation: steam 2s ease-in infinite; opacity: 0; }
@keyframes steam { 20% { opacity: 1; } 100% { opacity: 0; transform: translateY(-60px) scale(1.8); } }
.flame { width: 16px; height: 22px; border-radius: 50% 50% 50% 50% / 60% 60% 40% 40%; background: linear-gradient(#fde047, #f97316 60%, #dc2626); animation: flame 0.4s ease-in-out infinite alternate; transform-origin: bottom; }
@keyframes flame { to { transform: scaleY(1.35) scaleX(0.85); } }
.toss { bottom: 40%; opacity: 0; animation: toss 3.3s ease-in infinite; }
@keyframes toss { 0% { opacity: 0; transform: translate(-90px, -80px) rotate(0); } 10% { opacity: 1; } 45% { opacity: 1; transform: translate(0, -10px) rotate(300deg); } 55%, 100% { opacity: 0; transform: translate(0, 20px) rotate(360deg) scale(0.5); } }
.bubble-text { background: rgb(255 255 255 / 0.1); border: 1px solid var(--accent); animation: pulse 1.6s ease-in-out infinite; }
@keyframes pulse { 50% { box-shadow: 0 0 18px var(--accent); } }
</style>
