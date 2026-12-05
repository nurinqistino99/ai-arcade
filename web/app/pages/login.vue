<script setup lang="ts">
import type { Problem } from '~/types'

// Sign in, create an account, or ask for a reset link. The page only collects the form;
// the gateway checks every rule (password length, common passwords, username shape, rate limits).
const { signIn, register } = useSession()
const { call } = useApi()
const route = useRoute()

const mode = ref<'signin' | 'register' | 'forgot'>('signin')
const form = reactive({ email: '', username: '', password: '', password_again: '', grownUp: false })
const problem = ref<Problem | null>(null)
const notice = ref('')
const busy = ref(false)
// The player build turns password reset off when the player gave no email; the gateway says so in /health.
const resetOn = ref(true)
onMounted(async () => {
  const health = await call<{ password_reset?: boolean }>('health').catch(() => null)
  resetOn.value = health?.password_reset !== false
})

// Only go back to a page on this site after sign-in ("/games/quiz"), never to another website.
function nextPage() {
  const next = String(route.query.next ?? '/')
  return next.startsWith('/') && !next.startsWith('//') ? next : '/'
}

async function submit() {
  problem.value = null
  notice.value = ''
  busy.value = true
  try {
    if (mode.value === 'signin') {
      await signIn(form.email, form.password)
      await navigateTo(nextPage())
    } else if (mode.value === 'register') {
      await register({ email: form.email, username: form.username, password: form.password, password_again: form.password_again })
      await navigateTo('/')
    } else {
      const answer = await call<{ message: string }>('auth/forgot', { method: 'POST', body: { email: form.email } })
      notice.value = answer.message
    }
  } catch (error) {
    problem.value = error as Problem
  } finally {
    busy.value = false
  }
}

// The welcome screen first; the form opens with ENTER ARCADE (straight away when coming back from another page).
const entered = ref(Boolean(route.query.next))

// Live ticks while typing a new password. For comfort only: the gateway checks the real rules again.
const rules = computed(() => [
  { text: 'At least 10 characters', met: form.password.length >= 10 },
  { text: 'Not your email or username', met: form.password.length > 0
      && !(form.username && form.password.toLowerCase().includes(form.username.toLowerCase()))
      && !(form.email && form.password.toLowerCase().includes(form.email.split('@')[0]!.toLowerCase())) },
  { text: 'Both passwords match', met: form.password.length > 0 && form.password === form.password_again },
])

function switchTo(next: typeof mode.value) {
  mode.value = next
  problem.value = null
  notice.value = ''
}
</script>

<template>
  <section class="relative py-6 flex flex-col items-center text-center">
    <!-- Decoration only: floating neon shapes behind the welcome (hidden from screen readers). -->
    <div aria-hidden="true" class="pointer-events-none absolute inset-0 overflow-hidden hidden sm:block">
      <span class="float absolute left-[8%] top-10 text-5xl opacity-60">🔍</span>
      <span class="float absolute right-[10%] top-24 text-5xl opacity-60" style="animation-delay: -2s">🍳</span>
      <span class="float absolute left-[15%] bottom-6 text-5xl opacity-60" style="animation-delay: -4s">🎤</span>
      <span class="float absolute right-[18%] bottom-16 w-16 h-16 rounded-xl border-2 border-cyan/60 rotate-12" style="animation-delay: -1s" />
      <span class="float absolute left-[40%] top-2 w-10 h-10 rounded-full border-2 border-magenta/60" style="animation-delay: -3s" />
    </div>

    <p class="font-display text-cyan tracking-[0.3em] text-sm mt-4">WELCOME TO ARCADIA WORLD</p>
    <h1 class="glow-title font-display text-6xl sm:text-7xl font-extrabold leading-none my-3">
      <span class="text-cyan">AI</span> <span class="text-magenta">ARCADE</span>
    </h1>
    <p class="text-xl text-lilac mb-6">Enter the World of Intelligence.</p>

    <button v-if="!entered" class="btn btn-lg relative" @click="entered = true">ENTER ARCADE</button>
    <ul v-if="!entered" class="grid gap-3 sm:grid-cols-3 mt-8 max-w-3xl w-full text-left relative">
      <li class="card" data-game="mystery"><strong class="text-accent">🔍 Midnight Mansion</strong><br>Question suspects, solve the case.</li>
      <li class="card" data-game="kitchen"><strong class="text-accent">🍳 Fridge Wars</strong><br>An AI crew cooks your leftovers.</li>
      <li class="card" data-game="quiz"><strong class="text-accent">🎤 Quiz Showdown</strong><br>Race three AI contestants.</li>
    </ul>

    <div v-else class="glass relative w-full max-w-md p-6 text-left">
      <div class="flex gap-2 mb-4" role="tablist" aria-label="Account">
        <button role="tab" class="btn flex-1" :class="{ 'btn-quiet': mode !== 'signin' }" :aria-selected="mode === 'signin'" @click="switchTo('signin')">Sign in</button>
        <button role="tab" class="btn flex-1" :class="{ 'btn-quiet': mode !== 'register' }" :aria-selected="mode === 'register'" @click="switchTo('register')">Create account</button>
      </div>
      <h2 class="font-display text-2xl font-bold mb-1">
        {{ mode === 'signin' ? 'Welcome back' : mode === 'register' ? 'Join the arcade' : 'Forgot your password?' }}
      </h2>
      <p class="hint mb-3">Three AI games, one account.</p>

      <ProblemBanner :problem="problem" />
      <p v-if="notice" role="status" class="glass px-4 py-3 my-3"><StatusBadge kind="ok" /> {{ notice }}</p>

      <form class="flex flex-col gap-3" @submit.prevent="submit">
        <label class="label">Email
          <input v-model="form.email" class="field font-normal" type="email" autocomplete="email" required maxlength="320">
        </label>
        <label v-if="mode === 'register'" class="label">Username
          <input v-model="form.username" class="field font-normal" autocomplete="username" required minlength="3" maxlength="20" pattern="[A-Za-z0-9_]+">
          <small class="hint font-normal">3 to 20 letters, numbers or underscore. Others see this on the leaderboards.</small>
        </label>
        <label v-if="mode !== 'forgot'" class="label">Password
          <input v-model="form.password" class="field font-normal" type="password" required maxlength="256"
                 :autocomplete="mode === 'register' ? 'new-password' : 'current-password'" :minlength="mode === 'register' ? 10 : undefined">
        </label>
        <label v-if="mode === 'register'" class="label">Password again
          <input v-model="form.password_again" class="field font-normal" type="password" autocomplete="new-password" required maxlength="256">
        </label>
        <ul v-if="mode === 'register'" class="text-sm" aria-label="Password rules">
          <li v-for="rule in rules" :key="rule.text" :class="rule.met ? 'text-ok' : 'text-white/70'">
            <span aria-hidden="true">{{ rule.met ? '✔' : '○' }}</span> {{ rule.text }}<span class="sr-only-text">{{ rule.met ? ': done' : ': not yet' }}</span>
          </li>
          <li class="hint">Common passwords are refused too (the server checks every rule).</li>
        </ul>
        <label v-if="mode === 'register'" class="flex gap-2 items-start">
          <input v-model="form.grownUp" type="checkbox" required class="mt-1 w-5 h-5">
          <span>I am 18 or older, or I have my parent's or guardian's permission.</span>
        </label>

        <button class="btn btn-lg" :disabled="busy">
          {{ busy ? 'Please wait…' : mode === 'signin' ? 'Sign in' : mode === 'register' ? 'Create account' : 'Send reset link' }}
        </button>
      </form>

      <div class="flex flex-wrap gap-3 mt-4 text-sm">
        <button v-if="mode === 'forgot'" class="underline min-h-11" @click="switchTo('signin')">Back to sign in</button>
        <button v-if="mode === 'signin' && resetOn" class="underline min-h-11" @click="switchTo('forgot')">Forgot password?</button>
        <span v-if="!resetOn" class="hint">Password reset is off (no email was set up for this arcade).</span>
      </div>
    </div>
  </section>
</template>
