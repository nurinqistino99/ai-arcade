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

function switchTo(next: typeof mode.value) {
  mode.value = next
  problem.value = null
  notice.value = ''
}
</script>

<template>
  <section class="glass max-w-md mx-auto mt-6 p-6">
    <h1 class="font-display text-3xl font-bold mb-1">
      {{ mode === 'signin' ? 'Welcome back' : mode === 'register' ? 'Join the arcade' : 'Forgot your password?' }}
    </h1>
    <p class="text-white/70 mb-4">Three AI games, one account.</p>

    <ProblemBanner :problem="problem" />
    <p v-if="notice" role="status" class="glass px-4 py-3 my-3">{{ notice }}</p>

    <form class="flex flex-col gap-3" @submit.prevent="submit">
      <label>Email
        <input v-model="form.email" class="field" type="email" autocomplete="email" required maxlength="320">
      </label>
      <label v-if="mode === 'register'">Username
        <input v-model="form.username" class="field" autocomplete="username" required minlength="3" maxlength="20" pattern="[A-Za-z0-9_]+">
        <small class="text-white/60">3 to 20 letters, numbers or underscore. Others see this on the leaderboards.</small>
      </label>
      <label v-if="mode !== 'forgot'">Password
        <input v-model="form.password" class="field" type="password" required maxlength="256"
               :autocomplete="mode === 'register' ? 'new-password' : 'current-password'" :minlength="mode === 'register' ? 10 : undefined">
        <small v-if="mode === 'register'" class="text-white/60">At least 10 characters. Not a common password, not your email or username.</small>
      </label>
      <label v-if="mode === 'register'">Password again
        <input v-model="form.password_again" class="field" type="password" autocomplete="new-password" required maxlength="256">
      </label>
      <label v-if="mode === 'register'" class="flex gap-2 items-start">
        <input v-model="form.grownUp" type="checkbox" required class="mt-1">
        <span>I am 18 or older, or a parent or guardian has said I may use this site.</span>
      </label>

      <button class="btn" :disabled="busy">
        {{ busy ? 'Please wait…' : mode === 'signin' ? 'Sign in' : mode === 'register' ? 'Create account' : 'Send reset link' }}
      </button>
    </form>

    <div class="flex flex-wrap gap-3 mt-4 text-sm">
      <button v-if="mode !== 'signin'" class="underline" @click="switchTo('signin')">I have an account</button>
      <button v-if="mode !== 'register'" class="underline" @click="switchTo('register')">Create an account</button>
      <button v-if="mode !== 'forgot' && resetOn" class="underline" @click="switchTo('forgot')">Forgot password?</button>
      <span v-if="!resetOn" class="text-white/60">Password reset is off (no email was set up for this arcade).</span>
    </div>
  </section>
</template>
