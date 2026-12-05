<script setup lang="ts">
import type { Me, Problem } from '~/types'

// Settings. Motion, sound and music are remembered on this device. The account changes use routes the gateway
// already has (/account/password, /account/username, /auth/logout-all, /account/delete); the gateway checks
// the current password and every rule.
const { prefs, set } = usePrefs()
const music = useMusic()
const { me, signOut } = useSession()
const { call } = useApi()
const problem = ref<Problem | null>(null)
const notice = ref('')
const busy = ref(false)
const pw = reactive({ current_password: '', password: '', password_again: '' })
const name = reactive({ current_password: '', username: '' })
const remove = reactive({ password: '', sure: false })

async function run(action: () => Promise<string | void>) {
  problem.value = null
  notice.value = ''
  busy.value = true
  try {
    notice.value = (await action()) ?? ''
  } catch (error) {
    problem.value = error as Problem
  } finally {
    busy.value = false
  }
}

const changePassword = () => run(async () => {
  const answer = await call<{ message: string }>('account/password', { method: 'POST', body: { ...pw } })
  Object.assign(pw, { current_password: '', password: '', password_again: '' })
  return answer.message
})
const changeUsername = () => run(async () => {
  me.value = await call<Me>('account/username', { method: 'POST', body: { ...name } })
  name.current_password = ''
  return 'Your username has been changed.'
})
const signOutEverywhere = () => run(async () => {
  await call('auth/logout-all', { method: 'POST' })
  await signOut()
})
const deleteAccount = () => run(async () => {
  await call('account/delete', { method: 'POST', body: { password: remove.password } })
  me.value = null
  await navigateTo('/login')
})

function setVolume(event: Event) {
  const volume = Number((event.target as HTMLInputElement).value) / 100
  set({ volume })
  music.setVolume(volume)
}
</script>

<template>
  <section class="py-4 flex flex-col gap-5 max-w-3xl mx-auto">
    <h1 class="glow-title text-cyan font-display text-4xl font-extrabold text-center">Settings</h1>
    <ProblemBanner :problem="problem" />
    <p v-if="notice" role="status" class="glass px-4 py-3"><StatusBadge kind="ok" /> {{ notice }}</p>

    <div class="glass p-5 flex flex-col gap-4">
      <h2 class="text-2xl font-bold">On this device</h2>
      <label class="flex items-center gap-3 min-h-11">
        <input type="checkbox" class="w-6 h-6" :checked="prefs.motion" @change="set({ motion: !prefs.motion })">
        <span><strong>Motion</strong>: floating shapes and animations. Turn off if movement bothers you.</span>
      </label>
      <label class="flex items-center gap-3 min-h-11">
        <input type="checkbox" class="w-6 h-6" :checked="prefs.sound" @change="set({ sound: !prefs.sound })">
        <span><strong>Sound effects</strong>: short clicks, a portal whoosh, a quiz buzzer.</span>
      </label>
      <label class="flex items-center gap-3 min-h-11">
        <input type="checkbox" class="w-6 h-6" :checked="prefs.music" @change="set({ music: !prefs.music })">
        <span><strong>Music</strong>: a quiet loop for each area of the arcade.</span>
      </label>
      <label class="flex flex-col gap-1">
        <span><strong>Volume</strong>: {{ Math.round(prefs.volume * 100) }}%</span>
        <input type="range" min="0" max="100" step="5" :value="Math.round(prefs.volume * 100)" class="w-full max-w-sm h-11" @input="setVolume">
      </label>
      <p class="hint">These are remembered in this browser only.</p>
    </div>

    <form class="glass p-5 flex flex-col gap-3" @submit.prevent="changeUsername">
      <h2 class="text-2xl font-bold">Change username</h2>
      <label class="label">New username
        <input v-model="name.username" class="field font-normal" required minlength="3" maxlength="20" pattern="[A-Za-z0-9_]+" autocomplete="username">
      </label>
      <label class="label">Current password
        <input v-model="name.current_password" class="field font-normal" type="password" required maxlength="256" autocomplete="current-password">
      </label>
      <button class="btn self-start" :disabled="busy">Change username</button>
    </form>

    <form class="glass p-5 flex flex-col gap-3" @submit.prevent="changePassword">
      <h2 class="text-2xl font-bold">Change password</h2>
      <label class="label">Current password
        <input v-model="pw.current_password" class="field font-normal" type="password" required maxlength="256" autocomplete="current-password">
      </label>
      <label class="label">New password (at least 10 characters)
        <input v-model="pw.password" class="field font-normal" type="password" required minlength="10" maxlength="256" autocomplete="new-password">
      </label>
      <label class="label">New password again
        <input v-model="pw.password_again" class="field font-normal" type="password" required maxlength="256" autocomplete="new-password">
      </label>
      <button class="btn self-start" :disabled="busy">Change password</button>
      <p class="hint">Other devices are signed out when the password changes.</p>
    </form>

    <div class="glass p-5 flex flex-col gap-3">
      <h2 class="text-2xl font-bold">Sign out everywhere</h2>
      <p>Signs you out on every computer and phone, including this one.</p>
      <button class="btn btn-quiet self-start" :disabled="busy" @click="signOutEverywhere">Sign out everywhere</button>
    </div>

    <form class="glass p-5 flex flex-col gap-3 border-danger/60" @submit.prevent="deleteAccount">
      <h2 class="text-2xl font-bold text-danger">⚠ Delete account</h2>
      <p>Deletes your account and your results for good. You leave every leaderboard. This cannot be undone.</p>
      <label class="label">Password
        <input v-model="remove.password" class="field font-normal" type="password" required maxlength="256" autocomplete="current-password">
      </label>
      <label class="flex gap-2 items-center min-h-11">
        <input v-model="remove.sure" type="checkbox" class="w-6 h-6" required>
        <span>Yes, I really want to delete my account.</span>
      </label>
      <button class="btn btn-danger self-start" :disabled="busy || !remove.sure">Delete my account</button>
    </form>
  </section>
</template>
