<script setup lang="ts">
const { me, signOut } = useSession()
const route = useRoute()
const onGamePage = computed(() => route.path.startsWith('/games/'))
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <header class="glass m-3 px-4 py-3 flex flex-wrap items-center gap-3">
      <NuxtLink to="/" class="font-display text-2xl font-extrabold tracking-wide">
        <span class="text-cyan">AI</span> <span class="text-magenta">ARCADE</span>
      </NuxtLink>
      <nav v-if="me" class="flex flex-wrap items-center gap-2 ml-auto" aria-label="Main">
        <NuxtLink v-if="onGamePage" to="/" class="btn btn-quiet">← Back to Arcadia</NuxtLink>
        <NuxtLink to="/" class="btn btn-quiet">Home</NuxtLink>
        <NuxtLink to="/leaderboards" class="btn btn-quiet">Leaderboards</NuxtLink>
        <span class="px-2 text-sm leading-tight">
          <strong>{{ me.username }}</strong><br><span class="text-cyan">{{ me.game_id }}</span>
        </span>
        <button class="btn btn-quiet" @click="signOut">Sign out</button>
      </nav>
    </header>
    <main class="flex-1 w-full max-w-5xl mx-auto px-3 pb-10">
      <slot />
    </main>
  </div>
</template>
