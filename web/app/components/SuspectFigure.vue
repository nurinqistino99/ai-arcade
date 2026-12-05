<script setup lang="ts">
// The five Midnight Mansion suspects as small, cute moving characters (original SVG art), by the suspect ID
// the game uses. "talk" moves the mouth while their answer appears. Decoration only: the name is always
// written next to it in words. An unknown ID gets a plain guest.
const props = defineProps<{ id: string; talk?: boolean; size?: number }>()
const w = computed(() => props.size ?? 64)
const skin: Record<string, string> = { s1: '#f5d0b0', s2: '#e8b796', s3: '#d9a679', s4: '#f7dcc2', s5: '#c68a5b' }
</script>

<template>
  <div class="suspect inline-block" :class="[`who-${id}`, { talking: talk }]" aria-hidden="true">
    <svg :width="w" :height="w * 1.25" viewBox="0 0 80 100" class="body-move">
      <!-- legs -->
      <rect x="29" y="82" width="9" height="14" rx="3" fill="#1e1b2e" /><rect x="42" y="82" width="9" height="14" rx="3" fill="#1e1b2e" />

      <!-- Victor Hale, the charming nephew: maroon jacket, bow tie, slick hair, a monocle that glints. -->
      <g v-if="id === 's1'">
        <rect x="20" y="52" width="40" height="32" rx="8" fill="#881337" /><polygon points="34,52 40,64 46,52" fill="#fff1f2" />
        <g class="bow"><polygon points="32,54 40,58 32,62" fill="#facc15" /><polygon points="48,54 40,58 48,62" fill="#facc15" /></g>
        <rect class="arm-l" x="11" y="54" width="10" height="22" rx="4" fill="#881337" /><rect class="arm-r" x="59" y="54" width="10" height="22" rx="4" fill="#881337" />
      </g>
      <!-- Agnes Bramble, the strict housekeeper: grey dress, white apron, a feather duster always busy. -->
      <g v-else-if="id === 's2'">
        <rect x="20" y="52" width="40" height="32" rx="8" fill="#475569" /><rect x="27" y="58" width="26" height="26" rx="4" fill="#f8fafc" />
        <rect class="arm-l" x="11" y="54" width="10" height="22" rx="4" fill="#475569" />
        <g class="duster"><rect x="62" y="40" width="4" height="34" rx="2" fill="#92400e" /><ellipse cx="64" cy="38" rx="9" ry="7" fill="#f472b6" /></g>
        <rect x="59" y="54" width="10" height="22" rx="4" fill="#475569" />
      </g>
      <!-- Dr. Felix Moreau, the calm doctor: white coat and a stethoscope; strokes his chin and says "hmm". -->
      <g v-else-if="id === 's3'">
        <rect x="20" y="52" width="40" height="32" rx="8" fill="#f8fafc" /><rect x="35" y="52" width="10" height="32" fill="#0ea5e9" />
        <path d="M30 54 Q30 70 40 70 Q50 70 50 54" fill="none" stroke="#334155" stroke-width="2.5" /><circle cx="40" cy="72" r="3" fill="#94a3b8" />
        <rect x="11" y="54" width="10" height="22" rx="4" fill="#f8fafc" />
        <g class="chin-hand"><rect x="59" y="40" width="10" height="24" rx="4" fill="#f8fafc" /><circle cx="60" cy="42" r="4" :fill="skin.s3" /></g>
      </g>
      <!-- Lily Chen, the cheerful artist: a striped top, a paint palette and a brush that waves about. -->
      <g v-else-if="id === 's4'">
        <rect x="20" y="52" width="40" height="32" rx="8" fill="#fde68a" /><rect x="20" y="62" width="40" height="5" fill="#fb7185" /><rect x="20" y="74" width="40" height="5" fill="#fb7185" />
        <g class="palette"><ellipse cx="16" cy="72" rx="11" ry="8" fill="#d6a46c" /><circle cx="12" cy="69" r="2.5" fill="#ef4444" /><circle cx="18" cy="68" r="2.5" fill="#3b82f6" /><circle cx="20" cy="74" r="2.5" fill="#22c55e" /></g>
        <g class="brush"><rect x="62" y="34" width="3.5" height="28" rx="1.5" fill="#92400e" /><path d="M61 34 Q63.5 24 67 34 Z" fill="#a855f7" /></g>
        <rect x="59" y="54" width="10" height="22" rx="4" fill="#fde68a" />
      </g>
      <!-- Oscar Pike, the quiet gardener: green overalls, a straw hat and a little spade. -->
      <g v-else-if="id === 's5'">
        <rect x="20" y="52" width="40" height="32" rx="8" fill="#a16207" /><rect x="26" y="60" width="28" height="24" rx="3" fill="#15803d" />
        <rect x="28" y="52" width="4" height="10" fill="#15803d" /><rect x="48" y="52" width="4" height="10" fill="#15803d" />
        <rect x="11" y="54" width="10" height="22" rx="4" fill="#a16207" />
        <g class="spade"><rect x="62" y="46" width="3.5" height="26" rx="1.5" fill="#78350f" /><path d="M58 72 L70 72 L67 84 L61 84 Z" fill="#94a3b8" /></g>
        <rect x="59" y="54" width="10" height="22" rx="4" fill="#a16207" />
      </g>
      <g v-else><rect x="20" y="52" width="40" height="32" rx="8" fill="#6d28d9" /></g>

      <!-- the head, the same shape for everyone, with each one's own hair and face -->
      <g class="head">
        <rect x="19" y="14" width="42" height="38" rx="15" :fill="skin[id] ?? '#f5d0b0'" />
        <circle cx="25" cy="38" r="3.5" fill="#fda4af" opacity="0.7" /><circle cx="55" cy="38" r="3.5" fill="#fda4af" opacity="0.7" />
        <g class="eyes"><circle cx="31" cy="31" r="3.2" fill="#1e1b2e" /><circle cx="49" cy="31" r="3.2" fill="#1e1b2e" />
          <circle cx="32" cy="30" r="1" fill="white" /><circle cx="50" cy="30" r="1" fill="white" /></g>
        <ellipse class="mouth" cx="40" cy="42" rx="4" ry="2" fill="#7f1d1d" />

        <g v-if="id === 's1'"><path d="M18 26 Q20 8 42 10 Q60 10 62 24 Q48 14 30 20 Z" fill="#1e1b2e" />
          <circle class="monocle" cx="49" cy="31" r="6" fill="rgb(255 255 255 / 0.25)" stroke="#facc15" stroke-width="1.8" /></g>
        <g v-else-if="id === 's2'"><path d="M17 30 Q16 10 40 10 Q64 10 63 30 Q58 18 40 18 Q22 18 17 30 Z" fill="#94a3b8" /><circle cx="40" cy="8" r="7" fill="#94a3b8" />
          <path d="M26 25 L35 27 M54 25 L45 27" stroke="#1e1b2e" stroke-width="2" stroke-linecap="round" /></g>
        <g v-else-if="id === 's3'"><path d="M19 28 Q19 18 26 16 L26 26 Z M61 28 Q61 18 54 16 L54 26 Z" fill="#e5e7eb" />
          <circle cx="31" cy="31" r="6" fill="none" stroke="#334155" stroke-width="1.8" /><circle cx="49" cy="31" r="6" fill="none" stroke="#334155" stroke-width="1.8" />
          <path d="M33 46 Q40 49 47 46" fill="none" stroke="#e5e7eb" stroke-width="3" stroke-linecap="round" /></g>
        <g v-else-if="id === 's4'"><path d="M17 34 Q14 10 40 10 Q66 10 63 34 Q60 20 40 20 Q22 20 17 34 Z" fill="#111827" />
          <ellipse class="beret" cx="42" cy="11" rx="19" ry="6" fill="#dc2626" /><circle cx="42" cy="5" r="2.5" fill="#dc2626" /></g>
        <g v-else-if="id === 's5'"><path d="M24 44 Q40 56 56 44 L56 40 Q40 48 24 40 Z" fill="#78350f" />
          <g class="straw"><ellipse cx="40" cy="15" rx="28" ry="6" fill="#fcd34d" /><rect x="27" y="4" width="26" height="12" rx="5" fill="#fcd34d" /><rect x="27" y="11" width="26" height="3" fill="#b45309" /></g></g>
      </g>
    </svg>
  </div>
</template>

<style scoped>
svg * { transform-box: fill-box; transform-origin: center; }
.body-move { overflow: visible; animation: breathe 2.6s ease-in-out infinite; transform-origin: bottom center; }
@keyframes breathe { 50% { transform: translateY(-2px) scaleY(1.01); } }
.eyes { animation: blink 4.5s infinite; }
@keyframes blink { 0%, 95%, 100% { transform: scaleY(1); } 97% { transform: scaleY(0.1); } }
.talking .mouth { animation: talk 0.22s ease-in-out infinite alternate; }
@keyframes talk { to { transform: scaleY(2.6) scaleX(0.8); } }
.talking .body-move { animation: bob 0.5s ease-in-out infinite; }
@keyframes bob { 50% { transform: translateY(-3px) rotate(-1.5deg); } }

/* Each suspect's own little habit. */
.who-s1 .head { animation: tilt 3s ease-in-out infinite; transform-origin: bottom center; }
@keyframes tilt { 50% { transform: rotate(-5deg); } }
.who-s1 .monocle { animation: glint 3s ease-in-out infinite; }
@keyframes glint { 45%, 55% { stroke: white; filter: drop-shadow(0 0 3px white); } }
.who-s1 .bow { animation: spin-bow 4s ease-in-out infinite; }
@keyframes spin-bow { 50% { transform: rotate(12deg); } }
.who-s2 .duster { animation: dust 0.5s ease-in-out infinite alternate; transform-origin: 50% 100%; }
@keyframes dust { from { transform: rotate(-20deg); } to { transform: rotate(20deg); } }
.who-s3 .chin-hand { animation: stroke-chin 1.6s ease-in-out infinite; }
@keyframes stroke-chin { 50% { transform: translate(-3px, 2px); } }
.who-s3 .head { animation: nod 2.4s ease-in-out infinite; transform-origin: bottom center; }
@keyframes nod { 50% { transform: rotate(3deg) translateY(1px); } }
.who-s4 .brush { animation: paint 0.6s ease-in-out infinite alternate; transform-origin: 50% 100%; }
@keyframes paint { from { transform: rotate(-25deg); } to { transform: rotate(25deg); } }
.who-s4 .body-move { animation: hop 0.9s ease-in-out infinite; }
@keyframes hop { 50% { transform: translateY(-5px); } }
.who-s4 .beret { animation: beret 1.8s ease-in-out infinite; }
@keyframes beret { 50% { transform: rotate(-8deg); } }
.who-s5 .spade { animation: dig 2.2s ease-in-out infinite; transform-origin: 50% 0%; }
@keyframes dig { 50% { transform: rotate(14deg) translateY(2px); } }
.who-s5 .straw { animation: tip 4s ease-in-out infinite; }
@keyframes tip { 50% { transform: rotate(-6deg) translateY(1px); } }
</style>
