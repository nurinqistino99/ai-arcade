# AI Arcade

Three AI games behind one gateway: Midnight Mansion (LangGraph), Fridge Wars (CrewAI) and Quiz Showdown (Google ADK).
The model writes the words; Python code decides every outcome.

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
