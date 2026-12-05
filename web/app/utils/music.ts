// Which music file plays in each area (files are in web/public/audio, credited in the README).
// There is one track so far, so every area plays it; a room with its own file can point to it here
// (for example quiz: 'quiz.mp3'). A test checks that every file named here really exists.
export type Track = 'lobby' | 'mansion' | 'kitchen' | 'quiz'

export const MUSIC_FILE: Record<Track, string> = {
  lobby: 'lobby.mp3',
  mansion: 'lobby.mp3',
  kitchen: 'lobby.mp3',
  quiz: 'lobby.mp3',
}
