<script setup lang="ts">
import type { Problem } from '~/types'

// The emailed link looks like /reset-password#token=...  The part after # never reaches any server log,
// so the token is read here in the browser and sent once, in the body, to /api/auth/reset.
const { call } = useApi()
const token = ref('')
const form = reactive({ password: '', password_again: '' })
const problem = ref<Problem | null>(null)
const done = ref('')
const busy = ref(false)

onMounted(() => {
  token.value = new URLSearchParams(window.location.hash.slice(1)).get('token') ?? ''
  history.replaceState(null, '', window.location.pathname)  // take the token out of the address bar
})

async function submit() {
  problem.value = null
  busy.value = true
  try {
    const answer = await call<{ message: string }>('auth/reset', { method: 'POST', body: { token: token.value, ...form } })
    done.value = answer.message
  } catch (error) {
    problem.value = error as Problem
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="glass max-w-md mx-auto mt-6 p-6">
    <h1 class="font-display text-3xl font-bold mb-4">Choose a new password</h1>
    <ProblemBanner :problem="problem" />
    <div v-if="done">
      <p role="status" class="mb-4">{{ done }}</p>
      <NuxtLink to="/login" class="btn">Go to sign in</NuxtLink>
    </div>
    <p v-else-if="!token">This link has no reset code. Please use the link from the email, or <NuxtLink to="/login" class="underline">ask for a new one</NuxtLink>.</p>
    <form v-else class="flex flex-col gap-3" @submit.prevent="submit">
      <label>New password
        <input v-model="form.password" class="field" type="password" autocomplete="new-password" required minlength="10" maxlength="256">
      </label>
      <label>New password again
        <input v-model="form.password_again" class="field" type="password" autocomplete="new-password" required maxlength="256">
      </label>
      <button class="btn" :disabled="busy">{{ busy ? 'Please wait…' : 'Change password' }}</button>
    </form>
  </section>
</template>
