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

// On a game page the first link says "Back to Arcadia" (it never signs the player out).
const links = computed(() => [
  { to: '/', label: onGamePage.value ? '← Back to Arcadia' : 'Arcadia', icon: '🏠' },
  { to: '/profile', label: 'Profile', icon: '👤' }, { to: '/avatar', label: 'Avatar', icon: '🎨' },
  { to: '/leaderboards', label: 'Leaderboards', icon: '🏆' }, { to: '/settings', label: 'Settings', icon: '⚙️' },
])
// The link of the page you are on is lit up (game leaderboards count as Leaderboards).
function current(to: string) {
  if (to === '/') return route.path === '/'
  if (to === '/leaderboards') return route.path === '/leaderboards' || route.path.endsWith('/leaderboard')
  return route.path === to
}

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
    <header class="sticky top-0 z-40 px-3 pt-3">
      <div class="glass px-3 py-2 flex items-center gap-2">
        <NuxtLink to="/" class="font-display text-2xl font-extrabold tracking-wide glow-title shrink-0 px-1" aria-label="AI Arcade, home">
          <span class="text-cyan">AI</span> <span class="text-magenta">ARCADE</span>
        </NuxtLink>

        <template v-if="me">
          <!-- wide screens: the links in one row -->
          <nav aria-label="Main" class="hidden lg:flex items-center gap-1 ml-3">
            <NuxtLink v-for="link in links" :key="link.to" :to="link.to" class="nav-link" :class="{ 'nav-on': current(link.to) }"
                      :aria-current="current(link.to) ? 'page' : undefined">{{ link.label }}</NuxtLink>
          </nav>

          <div class="ml-auto flex items-center gap-1">
            <button class="icon-btn" :aria-pressed="prefs.music"
                    :aria-label="prefs.music ? 'Music is on. Turn it off' : 'Music is off. Turn it on'" @click="toggleMusic">
              <span aria-hidden="true">{{ prefs.music ? '🔊' : '🔇' }}</span>
            </button>
            <NuxtLink to="/profile" class="flex items-center gap-2 rounded-full pl-1 pr-3 min-h-11 hover:bg-white/5" aria-label="Your profile">
              <span class="w-9 h-9 rounded-full bg-night border border-cyan/60 flex items-center justify-center overflow-hidden shrink-0">
                <AvatarFigure :avatar="avatar" :size="26" />
              </span>
              <span class="hidden sm:block text-sm leading-tight">
                <strong class="block max-w-[9rem] truncate">{{ me.username }}</strong>
                <span class="text-cyan whitespace-nowrap text-xs">{{ me.game_id }}</span>
              </span>
            </NuxtLink>
            <button class="nav-link hidden lg:inline-flex" @click="signOut">Sign out</button>
            <button class="icon-btn lg:hidden" :aria-expanded="menuOpen" aria-controls="main-menu" :aria-label="menuOpen ? 'Close menu' : 'Open menu'"
                    @click="menuOpen = !menuOpen">
              <span aria-hidden="true" class="text-xl">{{ menuOpen ? '✕' : '☰' }}</span>
            </button>
          </div>
        </template>

        <template v-else>
          <span class="hidden md:block hint ml-3">Enter the World of Intelligence</span>
          <NuxtLink v-if="route.path !== '/login'" to="/login" class="btn ml-auto">Sign in / Register</NuxtLink>
        </template>
      </div>

      <!-- small screens: the links drop down under the bar -->
      <nav v-if="me && menuOpen" id="main-menu" aria-label="Main" class="glass mt-2 p-2 flex flex-col lg:hidden">
        <NuxtLink v-for="link in links" :key="link.to" :to="link.to" class="nav-link justify-start" :class="{ 'nav-on': current(link.to) }"
                  :aria-current="current(link.to) ? 'page' : undefined"><span aria-hidden="true">{{ link.icon }}</span> {{ link.label }}</NuxtLink>
        <button class="nav-link justify-start" @click="signOut"><span aria-hidden="true">🚪</span> Sign out</button>
      </nav>
    </header>
    <main id="main" class="flex-1 w-full max-w-6xl mx-auto px-3 pt-4 pb-10">
      <slot />
    </main>
    <footer class="site-footer glass mx-3 mb-3 mt-6 px-6 pt-6 pb-4">
      <div class="grid gap-6 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1fr_1fr]">
        <div>
          <p class="font-display text-2xl font-extrabold glow-title"><span class="text-cyan">AI</span> <span class="text-magenta">ARCADE</span></p>
          <p class="hint mt-1 max-w-xs">Enter the World of Intelligence: three games played against AI characters.</p>
        </div>
        <nav aria-label="Games">
          <p class="footer-title">Games</p>
          <ul><li v-for="game in GAMES" :key="game.id"><NuxtLink :to="`/games/${game.id}`" class="footer-link"><span aria-hidden="true">{{ game.icon }}</span> {{ game.title }}</NuxtLink></li></ul>
        </nav>
        <nav aria-label="Explore">
          <p class="footer-title">Explore</p>
          <ul>
            <li><NuxtLink to="/" class="footer-link">Arcadia</NuxtLink></li>
            <li><NuxtLink to="/leaderboards" class="footer-link">Leaderboards</NuxtLink></li>
            <li><NuxtLink to="/profile" class="footer-link">Profile</NuxtLink></li>
          </ul>
        </nav>
        <nav aria-label="About">
          <p class="footer-title">About</p>
          <ul>
            <li><NuxtLink to="/privacy" class="footer-link">Privacy</NuxtLink></li>
            <li><NuxtLink to="/terms" class="footer-link">Terms</NuxtLink></li>
            <li><NuxtLink to="/settings" class="footer-link">Settings</NuxtLink></li>
          </ul>
        </nav>
      </div>
      <div class="mt-5 pt-4 border-t border-white/10 flex flex-col sm:flex-row gap-3 sm:items-center sm:justify-between text-sm">
        <p class="hint">© 2026 AI Arcade · A student project</p>
        <p class="flex flex-wrap gap-1.5" aria-label="Made with">
          <span v-for="tool in ['Nuxt', 'FastAPI', 'LangGraph', 'CrewAI', 'Google ADK']" :key="tool" class="tool">{{ tool }}</span>
        </p>
      </div>
    </footer>
  </div>
</template>

<style scoped>
/* In the components layer, so Tailwind's show/hide classes (hidden, lg:inline-flex) still win. */
@layer components {
  /* Header links: small pills, the current page lit up. Still 44px tall for fingers. */
  .nav-link {
    display: inline-flex; align-items: center; gap: 0.4rem; min-height: 44px; padding: 0 0.85rem; white-space: nowrap;
    border-radius: 999px; font-weight: 600; font-size: 0.95rem; color: rgb(255 255 255 / 0.8);
    transition: background-color 150ms, color 150ms;
  }
  .nav-link:hover { background: rgb(255 255 255 / 0.07); color: white; }
  .nav-on { background: rgb(124 58 237 / 0.35); color: white; box-shadow: inset 0 0 0 1px rgb(196 181 253 / 0.5); }
  .icon-btn {
    display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px;
    border-radius: 999px; transition: background-color 150ms;
  }
  .icon-btn:hover { background: rgb(255 255 255 / 0.07); }
  /* Footer: small headings, links in a neat column (still 44px tall for fingers), tool names as small pills. */
  .footer-title { font-weight: 700; font-size: 0.8rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--color-cyan); margin-bottom: 0.25rem; }
  .footer-link { display: inline-flex; align-items: center; gap: 0.4rem; min-height: 44px; color: rgb(255 255 255 / 0.8); transition: color 150ms; }
  .footer-link:hover { color: white; text-decoration: underline; }
  .tool { font-size: 0.75rem; padding: 0.15rem 0.6rem; border-radius: 999px; border: 1px solid rgb(255 255 255 / 0.15); color: rgb(255 255 255 / 0.75); }
}
</style>
