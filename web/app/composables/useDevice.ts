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
  // The crowd after the critic's score (utils/kitchen.ts reactionFor): made by the browser, no sound files.
  // boo: a few low voices sliding down; hmm: one soft hum that rises and falls; yeay: voices jumping up, with a cheer.
  function react(name: 'boo' | 'hmm' | 'yeay') {
    if (!prefs.value.sound || !import.meta.client) return
    try {
      audio ??= new AudioContext()
      const now = audio.currentTime
      const loud = 0.12 * prefs.value.volume / 0.3
      const voice = (from: number, to: number, start: number, seconds: number, type: OscillatorType, wobble = 0) => {
        const tone = audio!.createOscillator()
        const volume = audio!.createGain()
        const soft = audio!.createBiquadFilter() // takes the buzz off, so it sounds more like a voice
        soft.type = 'lowpass'
        soft.frequency.value = 900
        tone.type = type
        tone.frequency.setValueAtTime(from, now + start)
        tone.frequency.linearRampToValueAtTime(to, now + start + seconds)
        if (wobble) { // a little shake in the voice
          const shake = audio!.createOscillator()
          const depth = audio!.createGain()
          shake.frequency.value = 6
          depth.gain.value = wobble
          shake.connect(depth).connect(tone.frequency)
          shake.start(now + start)
          shake.stop(now + start + seconds)
        }
        volume.gain.setValueAtTime(0.0001, now + start)
        volume.gain.exponentialRampToValueAtTime(loud, now + start + 0.08)
        volume.gain.exponentialRampToValueAtTime(0.0001, now + start + seconds)
        tone.connect(soft).connect(volume).connect(audio!.destination)
        tone.start(now + start)
        tone.stop(now + start + seconds)
      }
      if (name === 'boo') [190, 200, 215].forEach((pitch, n) => voice(pitch, pitch * 0.7, n * 0.04, 1.1, 'sawtooth', 4))
      if (name === 'hmm') { voice(180, 230, 0, 0.35, 'triangle'); voice(230, 170, 0.35, 0.5, 'triangle') }
      if (name === 'yeay') {
        [[330, 520], [392, 620], [440, 700]].forEach(([from, to], n) => voice(from!, to!, n * 0.03, 0.6, 'sawtooth', 8))
        ;[523, 659, 784].forEach((pitch, n) => voice(pitch, pitch, 0.6 + n * 0.1, 0.25, 'sine'))
      }
    } catch { /* no sound is fine */ }
  }
  return { play, react }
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
