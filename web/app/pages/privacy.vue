<script setup lang="ts">
// What the arcade really keeps, in plain words (from gateway/accounts.py, gateway/security.py, gateway/results.py).
</script>

<template>
  <article class="glass p-6 my-4 max-w-3xl mx-auto flex flex-col gap-3">
    <h1 class="glow-title text-cyan font-display text-4xl font-extrabold">Privacy</h1>
    <p>AI Arcade is a student project. This page says what it keeps about you and why.</p>
    <h2 class="font-display text-2xl font-bold mt-2">What the server keeps</h2>
    <ul class="list-disc pl-6 flex flex-col gap-1">
      <li><strong>Your email</strong>: to sign in and to send a password reset link. Other players never see it.</li>
      <li><strong>Your username and Game ID</strong>: shown on the leaderboards.</li>
      <li><strong>Your password</strong>: only as a one-way Argon2 hash. Nobody, not even the arcade, can read it back.</li>
      <li><strong>Your finished games</strong>: the result, points and effort, for the leaderboards and your profile.</li>
    </ul>
    <h2 class="font-display text-2xl font-bold mt-2">Cookies</h2>
    <p>Two sign-in cookies: one lasts 15 minutes, the other renews it for up to 7 days. They are HttpOnly, so scripts on the page cannot read them. There are no advertising or tracking cookies.</p>
    <h2 class="font-display text-2xl font-bold mt-2">On this device only</h2>
    <p>Your avatar and your settings (motion, sound, music) are saved in this browser and never sent to the server.</p>
    <h2 class="font-display text-2xl font-bold mt-2">The AI model</h2>
    <p>What you type in a game (a question to a suspect, the food in your fridge) is sent to the AI model the arcade uses, so it can answer. Your email and password are never sent. Please do not type personal details into a game.</p>
    <h2 class="font-display text-2xl font-bold mt-2">Deleting your account</h2>
    <p>Settings → Delete account removes your account and your results at once, and you leave every leaderboard.</p>
    <NuxtLink to="/" class="btn btn-quiet self-start mt-2">Back to Arcadia</NuxtLink>
  </article>
</template>
