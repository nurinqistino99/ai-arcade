import { MUSIC_FILE, type Track } from '~/utils/music'
import { cleanAvatar, type Avatar } from '~/utils/avatar'
import { cleanPrefs, type Prefs } from '~/utils/prefs'

// Things remembered in this browser only: the avatar and the settings. Nothing secret goes in localStorage.
// Every read and write is wrapped in try/catch: private windows and some browsers refuse storage.
const AVATAR_KEY = 'arcade.avatar'
const PREFS_KEY = 'arcade.prefs'

function readStored(key: string): unknown {
  try {
    return JSON.parse(localStorage.getItem(key) ?? 'null')
  } catch {
    return null
  }
}

function store(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
    return true
  } catch {
    return false
  }
}

export function useAvatar() {
  const avatar = useState<Avatar>('avatar', () => cleanAvatar(import.meta.client ? readStored(AVATAR_KEY) : null))
  function save(next: Avatar) {
    avatar.value = cleanAvatar(next)
    return store(AVATAR_KEY, avatar.value)
  }
  return { avatar, save }
}

export function usePrefs() {
  const prefs = useState<Prefs>('prefs', () => cleanPrefs(import.meta.client ? readStored(PREFS_KEY) : null))
  function set(change: Partial<Prefs>) {
    prefs.value = cleanPrefs({ ...prefs.value, ...change })
    store(PREFS_KEY, prefs.value)
    applyMotion()
  }
  // Motion off: main.css stops every animation when <html data-motion="off">.
  function applyMotion() {
    if (import.meta.client) document.documentElement.dataset.motion = prefs.value.motion ? 'on' : 'off'
  }
  return { prefs, set, applyMotion }
}

// Short sound effects made by the browser itself (no sound files): a click, a whoosh, a buzz, a happy chime.
// Silent unless the player turned Sound on in Settings.
const TONES = { click: [660, 0.06], whoosh: [220, 0.35], buzz: [140, 0.3], chime: [880, 0.4] } as const
let audio: AudioContext | null = null

export function useSound() {
  const { prefs } = usePrefs()
  function play(name: keyof typeof TONES) {
    if (!prefs.value.sound || !import.meta.client) return
    try {
      audio ??= new AudioContext()
      const [frequency, seconds] = TONES[name]
      const tone = audio.createOscillator()
      const volume = audio.createGain()
      tone.type = name === 'buzz' ? 'square' : 'sine'
      tone.frequency.setValueAtTime(frequency, audio.currentTime)
      if (name === 'whoosh') tone.frequency.exponentialRampToValueAtTime(880, audio.currentTime + seconds)
      volume.gain.setValueAtTime(0.15 * prefs.value.volume / 0.3, audio.currentTime)
      volume.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + seconds)
      tone.connect(volume).connect(audio.destination)
      tone.start()
      tone.stop(audio.currentTime + seconds)
    } catch { /* no sound is fine */ }
  }
  return { play }
}

// Background music: one looping track per area; which file each area plays is in utils/music.ts.
// Off until the player turns it on; pauses when the tab is hidden; a missing file is simply silent.
// Moving to an area that plays the same file keeps the song going instead of starting it again.
export type { Track } from '~/utils/music'
let player: HTMLAudioElement | null = null
let playing: string | null = null // the file that is playing now

export function useMusic() {
  const { prefs } = usePrefs()
  function play(track: Track | null) {
    if (!import.meta.client) return
    if (!prefs.value.music || !track) {
      player?.pause()
      playing = null
      return
    }
    const file = MUSIC_FILE[track]
    if (playing === file && player && !player.paused) return
    player?.pause() // never two tracks at once
    player = new Audio(`/audio/${file}`)
    player.loop = true
    player.volume = prefs.value.volume
    playing = file
    player.play().catch(() => { playing = null }) // blocked or missing: stay quiet
  }
  function setVolume(volume: number) {
    if (player) player.volume = volume
  }
  return { play, setVolume }
}

if (import.meta.client) {
  document.addEventListener('visibilitychange', () => {
    if (!player) return
    if (document.hidden) player.pause()
    else if (playing) player.play().catch(() => {})
  })
}
