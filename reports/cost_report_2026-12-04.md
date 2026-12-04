# Cost and latency report, 2026-12-04

Model: gpt-6-luna (all models used: gpt-6-luna). Default prices from .env: $0.1 input and $0.5 output per million tokens. Token counts come from each model reply. Warm-up runs are not counted.

Fixed scenarios: Midnight Mansion = 3 interrogations, 1 room search, 1 case-file question, 1 accusation; Fridge Wars = rice, egg, spinach, carrot, garlic (no allergies, 2 servings); Quiz Showdown = 5 rounds on Space, the player always picks the first option at once.

## Mystery

| Measure | Value |
|---|---|
| Runs counted | 20 (0 with a problem) |
| Model calls per game | average 5.0, maximum 5 |
| Latency per call | average 1.97 s, p50 1.51 s, p95 4.07 s |
| Latency per player action | p50 1.39 s, p95 3.65 s |
| Latency per whole game | average 10.2 s, p95 12.6 s |
| Tokens per game | input 995, output 439 (average) |
| Cost per game | average $0.0003, most expensive run $0.0004 |
| Error and retry rate | 0.0% of calls failed, 0.0% were retries |

## Kitchen

| Measure | Value |
|---|---|
| Runs counted | 20 (0 with a problem) |
| Model calls per game | average 4.1, maximum 7 |
| Latency per call | average 5.21 s, p50 3.78 s, p95 9.42 s |
| Latency per player action | p50 24.06 s, p95 51.95 s |
| Latency per whole game | average 28.6 s, p95 52.0 s |
| Tokens per game | input 2945, output 1211 (average) |
| Cost per game | average $0.0009, most expensive run $0.0019 |
| Error and retry rate | 0.0% of calls failed, 0.0% were retries |

## Quiz

| Measure | Value |
|---|---|
| Runs counted | 20 (0 with a problem) |
| Model calls per game | average 30.0, maximum 30 |
| Latency per call | average 2.23 s, p50 2.17 s, p95 3.02 s |
| Latency per player action | p50 0.00 s, p95 4.72 s |
| Latency per whole game | average 21.3 s, p95 23.4 s |
| Tokens per game | input 5793, output 935 (average) |
| Cost per game | average $0.0010, most expensive run $0.0011 |
| Error and retry rate | 0.0% of calls failed, 0.0% were retries |

## Whole arcade

| Measure | Value |
|---|---|
| Runs counted | 60 (0 with a problem) |
| Model calls per game | average 13.0, maximum 30 |
| Latency per call | average 2.51 s, p50 2.19 s, p95 5.08 s |
| Latency per player action | p50 0.02 s, p95 5.94 s |
| Latency per whole game | average 20.0 s, p95 34.6 s |
| Tokens per game | input 3244, output 862 (average) |
| Cost per game | average $0.0008, most expensive run $0.0019 |
| Error and retry rate | 0.0% of calls failed, 0.0% were retries |

## By model

| Model | Calls | Input tokens | Output tokens | Price in / out per M | Cost |
|---|---|---|---|---|---|
| gpt-6-luna | 782 | 194656 | 51708 | $0.1 / $0.5 | $0.0453 |

## Estimate

An average game (the three games played equally often) costs $0.0008: about **$0.0755 per 100 games** and **$0.7553 per 1,000 games**.

| Game | Per game | Per 100 games | Per 1,000 games |
|---|---|---|---|
| mystery | $0.0003 | $0.0319 | $0.3190 |
| kitchen | $0.0009 | $0.0900 | $0.9001 |
| quiz | $0.0010 | $0.1047 | $1.0469 |

The step that costs the most (cost) is **kitchen / cook**: 27% of the cost of all counted calls.

## One change to cut cost or latency

Not tested in this run. Run again with --compare reports/summary_previous.json --change "what you changed" to show before and after.
