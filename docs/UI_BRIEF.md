# AI ARCADE: Frontend Brief for Claude Code

> Use this brief only from Phase 11 of docs/PLAN.md onward, after the gateway and all three game services pass their tests.
> Read docs/STUDENT_BRIEF.md and docs/BACKEND_LOGIC_HANDOUT.pdf first. If this file and the brief ever disagree, the brief wins.

## 1. The vision in one paragraph

AI ARCADE is a glowing arcade city called **Arcadia World** that a player of any age can walk into. They make a blocky,
cheerful avatar, stroll across a neon plaza, and step through one of three portals: a foggy mansion where they solve a
mystery, a busy holographic kitchen where an AI crew cooks their leftovers, and a TV game-show stage where they race AI
contestants. Tagline: **"Enter the World of Intelligence."**

The feeling we want: *a Roblox-style hangout + a Cooking Dash-style kitchen + a Saturday-night quiz show*, built with
original art only (no Roblox, Cooking Dash or other brand names, logos, characters or assets).

## 2. The rule that never bends

**The page shows outcomes. It never decides them.**

| The page may | The page may never |
|---|---|
| Animate a score after the server sends it | Calculate, change or post a score |
| Count down a timer from the server's deadline | Decide whether an answer was in time |
| Show allergy warnings the server returns | Skip or replace the server's allergy check |
| Ask "Are you sure?" for the LangGraph pause | Judge an accusation |
| Show the correct answer after the server ends the round | Hold or receive the answer key, the killer or the weapon early |

Other fixed rules:

- Use only the endpoints listed in `arcade.json` and the gateway. If a feature needs an endpoint that does not exist, stop and tell me instead of inventing one.
- The browser talks only to Nuxt `server/api/`. The session cookie stays HttpOnly. Nothing secret goes into `localStorage`, a URL or a query string.
- No fake leaderboard rows, fake players or fake achievements. Empty data gets a friendly empty state ("Be the first champion!").
- Every game screen has a "Back to Arcadia" link that does not sign the player out.
- **Model agnostic:** the page never shows, sends or stores a model name, provider or key. Which model plays which role is decided on the server from `.env`. The page may show character names (Zippy Lee, Professor Aminah Hart, Captain Pun) but not the model behind them.

## 3. Built for every age (6 to 60)

- Big, readable text (body at least 16px) and touch targets of at least 44px.
- Colour is never the only signal: every warning, answer and status also has an icon, a shape or a word.
- Full keyboard play, visible focus rings, proper labels for screen readers.
- Respect `prefers-reduced-motion`, plus a Motion and a Sound toggle in Settings (both remembered per device).
- Nothing flashes more than 3 times per second (WCAG photosensitivity rule), including confetti and stage lights.
- Friendly, simple wording. Errors say what to do next: "Too many tries. Try again in 42 seconds."
- English and Bahasa Melayu with `@nuxtjs/i18n`.
- A 3-step first-time tutorial on each game screen, skippable, remembered per device.
- Registration shows "I am 18 or older, or I have my parent's or guardian's permission" (PDPA reg 3(3)).

## 4. Look and sound

- **Palette:** midnight navy background; electric purple and neon blue light; cyan and magenta accents; each game adds its own accent (mansion = moonlit violet, kitchen = warm tangerine, quiz = gold spotlight).
- **Surfaces:** glass panels with soft blur, gentle glows, rounded corners. Never bright white backgrounds.
- **Type:** one bold rounded display face for titles, one clean sans-serif for reading.
- **Motion:** short and purposeful (150-400 ms). One hero animation per screen at most.
- **Sound effects:** short UI clicks, a portal whoosh, a kitchen sizzle, a quiz buzzer. Off by default until the player turns it on.

### 4.1 Background music (frontend only, no backend changes)

- **Files:** `web/public/audio/lobby.mp3`, `mansion.mp3`, `kitchen.mp3`, `quiz.mp3`. I add the files myself. Short loops, compressed MP3 or OGG, ideally under 2 MB each.
- **Composable:** `useMusic.ts` plays one looping track per page (lobby, mansion, kitchen, quiz) and fades between tracks when the page changes. Default volume about 30%.
- **Off by default.** Browsers block autoplay, so music starts only after the player clicks the 🔊 button in the header (or turns it on in Settings).
- **Controls:** a 🔊/🔇 button in the header, plus Music on/off, Music volume and Sound effects on/off in Settings. Remember them per device in `localStorage`, wrapped in try/catch.
- **Polite behaviour:** pause when the browser tab is hidden; lower the music (duck) while a suspect reply streams or a quiz question is read; never play two tracks at once.
- **Licences:** only CC0 or clearly royalty-free music. No commercial songs and no music from other games. Add a "Music credits" section to `README.md` with title, author, source link and licence for each track.
- **Player build:** the audio files ship inside the built Nuxt pages; nothing is downloaded at run time.

## 5. Screens

### 5.1 Welcome (`/login`, signed out)

Animated plaza silhouette, floating neon shapes, the AI ARCADE logo, the tagline, and one big **ENTER ARCADE** button that
opens Sign in / Create account. Sign-up shows the password rules before typing and a live "meets the rules" tick (the server
checks again). Forgot password always answers "If that email has an account, a link is on its way." If email is not set up
in the Player build, show "Password reset is off".

### 5.2 Avatar Studio (`/avatar`)

A neon turntable with a blocky avatar. Tabs: Body colour, Hair, Outfit, Accessory, Expression. Item cards with a glow when
selected, Randomise, Reset, Save. Drag or arrow keys rotate the avatar.

**Saving:** the brief has no avatar endpoint. Before building, ask me which I want:
(a) save on this device only, with a small note saying so; or (b) a small `avatar` JSON field added to the gateway's
`User`, with size and shape validation and a test. Do not pretend to save to the server if (a) is chosen.

### 5.3 Arcadia World lobby (`/`)

- **Desktop:** a low-poly 3D plaza with TresJS. The avatar walks with WASD/arrow keys or click-to-move. Walking near a portal lights it up and shows its card and **ENTER** button.
- **Mobile, low-power devices or Motion off:** a polished 2D version with three large portal cards. Load the 3D scene lazily and fall back automatically.
- Each portal has a hologram showing the top 3 of that game's real leaderboard.
- Header on every page: avatar, username, Game ID, and Home, Profile, Avatar Studio, Leaderboards, Settings, Sign out.

| Portal | Look | Line | Button |
|---|---|---|---|
| Midnight Mansion | Gated mansion, fog, floating magnifying glass and clue cards | "Investigate the clues, question the suspects, and uncover the truth." | ENTER MYSTERY |
| Fridge Wars | Neon kitchen arena, floating ingredients, holographic recipe screens | "Hand your leftovers to an AI kitchen crew and impress the critic." | ENTER KITCHEN |
| Quiz Showdown | Game-show stage, spotlights, giant scoreboard | "Race three AI contestants and claim the champion title." | ENTER QUIZ |

### 5.4 Midnight Mansion (`/games/mystery`)

- **Mansion map:** rooms are fogged until searched (`search_room` result from the server).
- **Suspect cards:** original illustrated portraits, name, role, alibi; click to interrogate.
- **Interrogation:** a typed question (length limit shown), the reply streams word by word with a typewriter feel.
- **Evidence board:** found clues as cards pinned with red string.
- **Case files:** `consult_files` results shown as torn notebook pages with their source.
- **Questions left:** candles that go out one by one.
- **Accuse:** pick suspect + weapon, then a dramatic "Are you sure?" that resumes the paused LangGraph thread. The verdict comes from the server.
- Tone: a cozy mystery, spooky but never gory.

### 5.5 Fridge Wars (`/games/kitchen`) - Cooking Dash feel without changing the rules

The game is a CrewAI background job, not a speed game. Make **watching the crew work** the fun part:

- **Fridge:** ingredient chips the player drags onto the counter (a typed list is still available). The page sends the same ingredient list the API expects; the server cleans and validates it.
- **Order ticket:** the player's allergies pinned at the top like a restaurant ticket.
- **Four stations, one per agent:** Pantry Inspector (fridge), Chef (stove), Nutritionist (counter), Critic (judge's table). The job's progress lines decide which station lights up and which character animates.
- **Recipe card:** a plate appears, then the steps, then the nutrition info.
- **Critic score:** stars reveal one by one with a drumroll, using the server's score.
- **Redo:** the plate slides back to the kitchen; an attempt counter (1/3, 2/3, 3/3) uses the server's count.
- **Refused or allergy problem:** a large red badge with an icon and plain words.
- **Optional:** a plating mini-game while waiting, labelled "Just for fun - no points". It sends nothing to the server.

### 5.6 Quiz Showdown (`/games/quiz`)

- **Stage:** three podiums with original characters for the Rookie, the Professor and the Joker; the host's line in a speech bubble.
- **Question screen:** answers A-D, each with its own colour **and** shape (triangle, circle, square, star).
- **Timer ring:** counts down from the deadline the server sends. Only the server decides lateness.
- **Reveal order:** player locks in, then each AI contestant's pick flips over, then the correct answer appears **only after** the server ends the round, then scores roll up.
- **Round tracker** and a live session scoreboard.
- **Final screen:** a 1-2-3 podium, gentle confetti for a win, a funny (never sad) animation for a loss, "Play again" and "Back to Arcadia".

### 5.7 Profile and leaderboards

- `/profile`: avatar, username, Game ID, and games played and finished if the backend provides them; otherwise a clear "coming soon" state.
- `/games/<game>/leaderboard` for each game: top 10 with username and Game ID only (never email), plus "Your rank" even outside the top 10. The same board also appears on each game screen.

## 6. Every screen handles every state

Loading (themed: fog rolls in, pans sizzle, spotlights sweep), empty, success, error, game busy (429: read `Retry-After`
and count down), game not running (health check failed), model slow, and session expired (send to `/login` and come back
after signing in).

## 7. Technical rules

- Nuxt 4, Vue 3 Composition API, TypeScript, Tailwind CSS. Pinia only for shared client state.
- One composable per game (`useMystery`, `useKitchen`, `useQuiz`) holding all API calls; components never call `fetch` directly.
- TypeScript types for every request and response, matching the real gateway responses.
- A route guard for comfort only; the gateway refuses on its own.
- Lazy-load TresJS and GSAP; compress images and 3D models; 3D assets must be original or CC0 (for example Kenney or Quaternius), with credits in the README.
- No horizontal scrolling at 360px wide.

## 8. How to work with me

Do this in small steps, one at a time, on a branch per step:

1. **Inspect:** read the gateway routes and `arcade.json`, list every endpoint and response shape, and tell me anything missing. No code yet.
2. **Design system:** colours, fonts, spacing, buttons, glass panel, cards, and a `/styleguide` page to see them.
3. **Welcome and auth pages.**
4. **Picker as a 2D lobby first**, then the 3D Arcadia World with its fallback.
5. **Avatar Studio** (after I choose how saving works).
6. **One game screen at a time:** mystery, then kitchen, then quiz, each connected to the real API.
7. **Profile and leaderboards.**
8. **Polish:** accessibility pass, reduced motion, mobile, translations.
9. **Background music and sound effects** (section 4.1), last of all.

After each step, tell me: what was done, which files changed, which endpoints are connected, what is left, and any
assumption you made. Then explain the main code in simple English so I can explain it to my lecturer.
