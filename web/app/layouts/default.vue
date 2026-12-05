<script setup lang="ts">
import type { Track } from '~/composables/useDevice'

// The header on every page: avatar, username, Game ID, and the main links. On a game page it also shows
// "Back to Arcadia" (which never signs the player out).
const { me, signOut } = useSession()
const { avatar } = useAvatar()
const { prefs, set, applyMotion } = usePrefs()
const music = useMusic()
const route = useRoute()
const onGamePage = computed(() => route.path.startsWith('/games/') && !route.path.endsWith('/leaderboard'))
const menuOpen = ref(false)

const LINKS = [
  { to: '/', label: 'Home' }, { to: '/profile', label: 'Profile' }, { to: '/avatar', label: 'Avatar Studio' },
  { to: '/leaderboards', label: 'Leaderboards' }, { to: '/settings', label: 'Settings' },
]

// One music track per area of the arcade.
const track = computed<Track | null>(() => {
  if (!me.value) return null
  if (route.path === '/games/mystery') return 'mansion'
  if (route.path === '/games/kitchen') return 'kitchen'
  if (route.path === '/games/quiz') return 'quiz'
  return 'lobby'
})
watch([track, () => prefs.value.music], () => music.play(track.value))
watch(() => route.path, () => { menuOpen.value = false })
onMounted(applyMotion)

function toggleMusic() {
  set({ music: !prefs.value.music })
}
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <a href="#main" class="sr-only focus:not-sr-only focus:absolute focus:m-3 focus:p-3 focus:rounded-xl focus:bg-night-2">Skip to the page</a>
    <header class="glass m-3 px-4 py-2 flex flex-wrap items-center gap-3">
      <NuxtLink to="/" class="font-display text-2xl font-extrabold tracking-wide glow-title">
        <span class="text-cyan">AI</span> <span class="text-magenta">ARCADE</span>
      </NuxtLink>
      <NuxtLink v-if="me && onGamePage" to="/" class="btn btn-quiet">← Back to Arcadia</NuxtLink>
      <template v-if="me">
        <div class="ml-auto flex items-center gap-2">
          <button class="btn btn-quiet px-3" :aria-pressed="prefs.music"
                  :aria-label="prefs.music ? 'Music is on. Turn it off' : 'Music is off. Turn it on'" @click="toggleMusic">
            <span aria-hidden="true">{{ prefs.music ? '🔊' : '🔇' }}</span>
          </button>
          <NuxtLink to="/profile" class="flex items-center gap-2 rounded-xl px-2 hover:bg-white/5">
            <AvatarFigure :avatar="avatar" :size="34" />
            <span class="text-sm leading-tight"><strong>{{ me.username }}</strong><br><span class="text-cyan whitespace-nowrap">{{ me.game_id }}</span></span>
          </NuxtLink>
          <button class="btn btn-quiet md:hidden" :aria-expanded="menuOpen" aria-controls="main-menu" @click="menuOpen = !menuOpen">Menu</button>
        </div>
        <nav id="main-menu" aria-label="Main" class="w-full md:w-auto md:flex flex-wrap gap-2" :class="menuOpen ? 'flex' : 'hidden'">
          <NuxtLink v-for="link in LINKS" :key="link.to" :to="link.to" class="btn btn-quiet"
                    :aria-current="route.path === link.to ? 'page' : undefined">{{ link.label }}</NuxtLink>
          <button class="btn btn-quiet" @click="signOut">Sign out</button>
        </nav>
      </template>
    </header>
    <main id="main" class="flex-1 w-full max-w-6xl mx-auto px-3 pb-10">
      <slot />
    </main>
  </div>
</template>
