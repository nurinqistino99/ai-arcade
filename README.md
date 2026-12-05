# AI Arcade

Three AI games in your browser: **Midnight Mansion** (question the suspects and name the thief), **Fridge Wars**
(an AI kitchen cooks from your fridge, and never with your allergens) and **Quiz Showdown** (beat three AI players).
The AI writes the words; the program decides every outcome: who wins, the scores, the allergy checks and the timers.

## Play

You need nothing else first: no Python, no Node.js, no Docker, no terminal. You do need your own **model key**
(the game asks for it the first time) and an internet connection.

### 1. Download

Open the repository's **Releases** page (on the right of the GitHub page) and download the file for your computer:

| Your computer | File |
|---|---|
| Windows 10 or 11 (64-bit) | `AI-Arcade-Setup-<version>.exe` |
| Ubuntu, Debian, Linux Mint | `ai-arcade_<version>_amd64.deb` |
| Any other 64-bit Linux | `ai-arcade-<version>-linux-x86_64.tar.gz` |

### 2. Install

- **Windows**: double-click the `.exe`. Windows may say "Windows protected your PC" because the installer is not
  signed by a company: click **More info**, then **Run anyway**. It installs for you only (no administrator
  password) and adds **AI Arcade** to the Start menu.
- **Ubuntu / Debian**: double-click the `.deb` and click **Install** (or `sudo apt install ./ai-arcade_<version>_amd64.deb`).
  **AI Arcade** appears in your applications.
- **Other Linux**: unpack the `.tar.gz` anywhere and open `ai-arcade/ai-arcade`.

### 3. The first start

Open **AI Arcade** from the Start menu or your applications. The first time, a small window asks for:

- **Model key** (required). Paste your key and click **Test key**: it makes one tiny call and says whether the key
  works. The key is saved only in your own settings file on this computer; it is never sent anywhere except to the
  model provider.
- **Email and app password** (optional), only for "Forgot password". For Gmail, turn on 2-Step Verification, then
  make an app password at https://myaccount.google.com/apppasswords. Without them, the arcade works normally and the
  sign-in page says **"Password reset is off"**.

Click **Save and start**. You can change them later with the **Settings...** button.

### 4. Play

Your browser opens at `http://127.0.0.1:3100` (another number if 3100 is busy). Create an account (it lives only on
this computer), pick a game and play. **Keep the small AI Arcade window open while you play: closing it stops the
games.** To play again later, open AI Arcade again.

### Your data

| What | Where |
|---|---|
| Accounts, scores, saved mysteries, your settings and key | Windows: `%LOCALAPPDATA%\AI Arcade` &nbsp; Linux: `~/.local/share/ai-arcade` |
| The program | Windows: `%LOCALAPPDATA%\Programs\AI Arcade` &nbsp; Linux: `/opt/ai-arcade` (or where you unpacked it) |

Installing a new version replaces the program only, so your accounts, scores and settings stay. Uninstalling also
keeps your data; delete the data folder above to remove it too. The "too many tries" counters are kept in the
program's memory (it is one program on one computer), so they start again from zero when you restart AI Arcade.

### What it costs

You pay your model provider for what you play. With the model in our last report (gpt-6-luna at $0.10 per million
input tokens and $0.50 per million output tokens, 5 December 2026), **an average game costs about $0.0008**, so about
$0.83 for 1,000 games: Midnight Mansion $0.0003, Fridge Wars $0.0012 and Quiz Showdown $0.0010 per game. Each
player can make at most 300 model moves a day. Details: [reports/cost_report_2026-12-05.md](reports/cost_report_2026-12-05.md).

## Troubleshooting

| What you see | What to do |
|---|---|
| "Windows protected your PC" | Click **More info**, then **Run anyway** (the installer is not code-signed) |
| **Test key** says the key did not work | Copy the key again, without spaces; check that your provider account has credit |
| The window says "Could not start" | Close it and open AI Arcade again. If it happens again, look in the `logs` folder inside your data folder |
| The browser did not open | Click **Open the arcade** in the AI Arcade window |
| "AI Arcade is already running" | It is open already: look for its window (or the browser tab) |
| A game says "The game took too long to answer" | The model was slow: try again in a moment |
| "Too many tries. Try again in ... seconds." | Wait for the countdown; the limits protect your model budget |
| "You have used today's model budget" | The daily limit of 300 model moves is reached; it resets at midnight (UTC) |
| "Password reset is off" | No email was set up: open **Settings...** in the AI Arcade window and add one |
| The first start is slow | The first start after installing takes up to a minute or two; later starts are faster |

## For developers

To change the code, see [DEVELOPING.md](DEVELOPING.md) (set up, start, test, rules for collaborators) and
[ARCHITECTURE.md](ARCHITECTURE.md) (how a click travels through the system). The whole system also starts with one
command, on the free practice model: `docker compose up -d --build --wait`, then http://localhost:3100.
More: [SECURITY.md](SECURITY.md), [HARNESS.md](HARNESS.md), [PRODUCTION.md](PRODUCTION.md), [evals/README.md](evals/README.md).

## Leaderboards

There is one board per game. Each board shows only the username and the public Game ID, never the email.

A result is recorded only by the gateway, and only when a game service says in its own answer that the game has
finished. There is no route that accepts a score from the page. Each finished game has a unique `game_ref`, so it is
counted once, even if the "finished" answer arrives again (a retry, a refresh or a double click). The gateway also
checks every report: the outcome must be one this game can have, and the points and effort must be whole numbers in
range. If a report fails a check, it is not recorded. Deleting an account removes its results from every board at once.

| Game | Points mean | Effort means | Ranking rule |
|---|---|---|---|
| Midnight Mansion | 1 for a solved case, 0 for a wrong accusation | questions used | most cases solved, then fewest questions used in total, then whoever got there first |
| Fridge Wars | the critic's score (1-10) for a served dish, 0 when not served | redos (0-2) | highest total of critic scores for served dishes, then fewest redos, then whoever got there first |
| Quiz Showdown | the player's points in the game (10 per right answer) | rounds played | most total points across finished games, then most games finished, then whoever got there first |

Why these rules:

- **Mystery:** solving is the goal. Fewer questions shows better detective work, not luck.
- **Kitchen:** only dishes that passed the critic count (refused dishes score nothing). Fewer redos rewards getting it
  right the first time.
- **Quiz:** points come only from the server comparing each pick with the answer key. Finishing games shows commitment.
  Unfinished games give nothing.
- **"Got there first":** this breaks every remaining tie, so two players never share a rank without a reason. The
  player who reached the score earlier keeps the higher place.

The boards are cached for 30 seconds. A new result, or a deleted account, clears the cache at once.

## Music credits

There is one music track, `web/public/audio/lobby.mp3`, and every area plays it (the list is in `web/app/utils/music.ts`).
Music is off until the player turns it on (the 🔇 button or Settings).

- Music track: Glass Shop by Calima. Source: https://freetouse.com/music. Free Music No Copyright (Safe).

To give a room its own music, put a royalty-free loop in `web/public/audio/`, point the room to it in `music.ts`,
and list it here with its title, author, source link and licence. The sound effects are made by the browser and need no files.
Fonts: Baloo 2 and Inter (SIL Open Font License 1.1), shipped inside the page through @fontsource.
