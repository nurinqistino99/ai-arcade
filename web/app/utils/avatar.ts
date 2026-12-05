// The Avatar Studio's parts. The avatar is saved in this browser only (docs/FRONTEND_DECISIONS.md), never on the server.
export const AVATAR_PARTS = {
  body: [
    { id: 'sky', label: 'Sky', colour: '#7dd3fc' }, { id: 'teal', label: 'Teal', colour: '#5eead4' },
    { id: 'peach', label: 'Peach', colour: '#fdba74' }, { id: 'lilac', label: 'Lilac', colour: '#c4b5fd' },
    { id: 'mint', label: 'Mint', colour: '#86efac' }, { id: 'cocoa', label: 'Cocoa', colour: '#a16207' },
  ],
  hair: [
    { id: 'none', label: 'None', colour: '' }, { id: 'spiky', label: 'Spiky', colour: '#facc15' },
    { id: 'bob', label: 'Bob', colour: '#e879f9' }, { id: 'cap', label: 'Cap', colour: '#22d3ee' },
  ],
  outfit: [
    { id: 'tee', label: 'T-shirt', colour: '#7c3aed' }, { id: 'hoodie', label: 'Hoodie', colour: '#2563eb' },
    { id: 'apron', label: 'Chef apron', colour: '#fb923c' }, { id: 'coat', label: 'Detective coat', colour: '#78716c' },
  ],
  accessory: [
    { id: 'none', label: 'None', colour: '' }, { id: 'glasses', label: 'Glasses', colour: '#e5e7eb' },
    { id: 'headset', label: 'Headset', colour: '#f87171' }, { id: 'star', label: 'Star badge', colour: '#facc15' },
  ],
  expression: [
    { id: 'smile', label: 'Smile', colour: '' }, { id: 'grin', label: 'Big grin', colour: '' },
    { id: 'cool', label: 'Cool', colour: '' }, { id: 'wow', label: 'Wow', colour: '' },
  ],
} as const

export type AvatarPart = keyof typeof AVATAR_PARTS
export type Avatar = { [part in AvatarPart]: string }

export const DEFAULT_AVATAR: Avatar = { body: 'sky', hair: 'spiky', outfit: 'tee', accessory: 'none', expression: 'smile' }

/** Anything read back from storage, turned into a valid avatar: unknown parts become the default. */
export function cleanAvatar(raw: unknown): Avatar {
  const given = raw && typeof raw === 'object' && !Array.isArray(raw) ? raw as Record<string, unknown> : {}
  const avatar = { ...DEFAULT_AVATAR }
  for (const part of Object.keys(AVATAR_PARTS) as AvatarPart[]) {
    const value = given[part]
    if (AVATAR_PARTS[part].some(option => option.id === value)) avatar[part] = value as string
  }
  return avatar
}

export function randomAvatar(random: () => number = Math.random): Avatar {
  const avatar = { ...DEFAULT_AVATAR }
  for (const part of Object.keys(AVATAR_PARTS) as AvatarPart[]) {
    const options = AVATAR_PARTS[part]
    avatar[part] = options[Math.floor(random() * options.length)]!.id
  }
  return avatar
}

/** The colour of the chosen option (for drawing). */
export function partColour(part: AvatarPart, id: string) {
  return AVATAR_PARTS[part].find(option => option.id === id)?.colour ?? ''
}
