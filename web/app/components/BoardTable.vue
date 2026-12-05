<script setup lang="ts">
import type { Board } from '~/types'

// One leaderboard as the gateway ranked it. The order and the numbers come from the server; nothing is sorted here.
const props = defineProps<{ board: Board; columns: [string, string]; limit?: number }>()
const rows = computed(() => props.board.top.slice(0, props.limit ?? props.board.top.length))
const youShownAlready = computed(() => rows.value.some(row => row.game_id === props.board.you?.game_id))
</script>

<template>
  <div>
    <p class="text-sm text-white/60 mb-2">{{ board.rule }}</p>
    <p v-if="!board.top.length" class="text-white/70">🏆 No one is on this board yet. Be the first champion!</p>
    <table v-else class="w-full text-left">
      <thead class="text-white/60 text-sm">
        <tr><th class="py-1">#</th><th>Player</th><th class="capitalize">{{ columns[0] }}</th><th class="capitalize">{{ columns[1] }}</th></tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.game_id" class="border-t border-white/10" :class="{ 'text-cyan font-bold': row.game_id === board.you?.game_id }">
          <td class="py-1">{{ row.rank <= 3 ? ['🥇', '🥈', '🥉'][row.rank - 1] : row.rank }}<span v-if="row.rank <= 3" class="sr-only">{{ row.rank }}</span></td><td>{{ row.username }}</td><td>{{ row[columns[0]] }}</td><td>{{ row[columns[1]] }}</td>
        </tr>
        <tr v-if="board.you && !youShownAlready" class="text-cyan font-bold border-t border-white/20">
          <td class="py-1">{{ board.you.rank }}</td><td>{{ board.you.username }} (you)</td>
          <td>{{ board.you[columns[0]] }}</td><td>{{ board.you[columns[1]] }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
