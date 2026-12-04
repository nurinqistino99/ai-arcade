# Cost and latency report, 2026-12-05

Model: gpt-6-luna (all models used: gpt-6-luna). Default prices from .env: $0.1 input and $0.5 output per million tokens. Token counts come from each model reply. Warm-up runs are not counted.

Fixed scenarios: Midnight Mansion = 3 interrogations, 1 room search, 1 case-file question, 1 accusation; Fridge Wars = rice, egg, spinach, carrot, garlic (no allergies, 2 servings); Quiz Showdown = 5 rounds on Space, the player always picks the first option at once.

## Mystery

| Measure | Value |
|---|---|
| Runs counted | 20 (0 with a problem) |
| Model calls per game | average 5.0, maximum 5 |
| Latency per call | average 1.61 s, p50 1.29 s, p95 3.25 s |
| Latency per player action | p50 1.12 s, p95 3.03 s |
| Latency per whole game | average 8.3 s, p95 9.4 s |
| Tokens per game | input 995, output 407 (average) |
| Cost per game | average $0.0003, most expensive run $0.0004 |
| Error and retry rate | 0.0% of calls failed, 0.0% were retries |

## Kitchen

| Measure | Value |
|---|---|
| Runs counted | 20 (0 with a problem) |
| Model calls per game | average 6.4, maximum 8 |
| Latency per call | average 3.57 s, p50 3.08 s, p95 6.43 s |
| Latency per player action | p50 28.76 s, p95 40.45 s |
| Latency per whole game | average 30.4 s, p95 40.5 s |
| Tokens per game | input 3383, output 1638 (average) |
| Cost per game | average $0.0012, most expensive run $0.0018 |
| Error and retry rate | 0.0% of calls failed, 0.0% were retries |

## Quiz

| Measure | Value |
|---|---|
| Runs counted | 20 (0 with a problem) |
| Model calls per game | average 30.0, maximum 30 |
| Latency per call | average 2.08 s, p50 1.99 s, p95 3.11 s |
| Latency per player action | p50 0.00 s, p95 4.45 s |
| Latency per whole game | average 19.4 s, p95 21.4 s |
| Tokens per game | input 5779, output 930 (average) |
| Cost per game | average $0.0010, most expensive run $0.0011 |
| Error and retry rate | 0.0% of calls failed, 0.0% were retries |

## Whole arcade

| Measure | Value |
|---|---|
| Runs counted | 60 (0 with a problem) |
| Model calls per game | average 13.8, maximum 30 |
| Latency per call | average 2.25 s, p50 2.07 s, p95 4.15 s |
| Latency per player action | p50 0.02 s, p95 5.34 s |
| Latency per whole game | average 19.3 s, p95 40.0 s |
| Tokens per game | input 3386, output 992 (average) |
| Cost per game | average $0.0008, most expensive run $0.0018 |
| Error and retry rate | 0.0% of calls failed, 0.0% were retries |

## By model

| Model | Calls | Input tokens | Output tokens | Price in / out per M | Cost |
|---|---|---|---|---|---|
| gpt-6-luna | 828 | 203150 | 59497 | $0.1 / $0.5 | $0.0501 |

## Estimate

An average game (the three games played equally often) costs $0.0008: about **$0.0834 per 100 games** and **$0.8344 per 1,000 games**.

| Game | Per game | Per 100 games | Per 1,000 games |
|---|---|---|---|
| mystery | $0.0003 | $0.0303 | $0.3031 |
| kitchen | $0.0012 | $0.1157 | $1.1573 |
| quiz | $0.0010 | $0.1043 | $1.0428 |

The step that costs the most (cost) is **kitchen / cook**: 27% of the cost of all counted calls.

## One change to cut cost or latency

Change tested: **The kitchen nutritionist runs once, for the dish the player sees, not on every attempt**

| Game | Measure | Before | After |
|---|---|---|---|
| mystery | Cost per game | $0.0003 | $0.0003 |
| mystery | Latency per game | 8.4 s | 8.3 s |
| mystery | Calls per game | 5.0 | 5.0 |
| mystery | Input tokens per game | 995 | 995 |
| mystery | Output tokens per game | 434 | 407 |
| kitchen | Cost per game | $0.0010 | $0.0012 |
| kitchen | Latency per game | 29.1 s | 30.4 s |
| kitchen | Calls per game | 4.7 | 6.4 |
| kitchen | Input tokens per game | 3356 | 3383 |
| kitchen | Output tokens per game | 1406 | 1638 |
| quiz | Cost per game | $0.0010 | $0.0010 |
| quiz | Latency per game | 18.2 s | 19.4 s |
| quiz | Calls per game | 30.0 | 30.0 |
| quiz | Input tokens per game | 5782 | 5779 |
| quiz | Output tokens per game | 936 | 930 |
