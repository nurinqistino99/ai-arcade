// Midnight Mansion decoration helpers: they only read what the game already sent.

// Who said a line in the case notes, so the page can draw the right character next to it.
// The game writes "Detective", "Narrator", "Clue", "Case files" or a suspect's name (mystery/graph.py).
export type Speaker = string | 'detective' | 'narrator' | 'clue' | 'files'
const OTHERS: Record<string, Speaker> = { Detective: 'detective', Narrator: 'narrator', Clue: 'clue', 'Case files': 'files' }

export function speakerOf(who: string, suspects: { id: string; name: string }[]): Speaker {
  return OTHERS[who] ?? suspects.find(suspect => suspect.name === who)?.id ?? 'narrator'
}
