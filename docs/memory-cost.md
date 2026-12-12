# Memory cost: why Honcho can cost a lot, and how to keep it cheap

Honcho stores what your agent sees and learns facts from it. Most of its cost comes from one feature: **dialectic** calls, where Honcho asks a model to write an answer about the user. Honcho cloud charges each dialectic call by its reasoning level. Storing messages costs little.

## Where the dialectic calls come from

The stock Hermes Honcho plugin calls dialectic by itself when automatic recall is on:

- Once when a session starts (a "prewarm" call).
- Then every few turns (`dialecticCadence`).
- More than once each time when `dialecticDepth` is above 1.

The level can also rise by itself. In plugin versions with `reasoningHeuristic` (on by default), a message of 120 characters or more gets one level higher, and 400 or more gets two, up to `reasoningLevelCap` (default `high`). Newer plugin versions default the automatic call to `medium`.

With several agents and many sessions, these calls add up quickly.

## Fixes for the stock plugin

- Turn off automatic dialectic: `recallMode: tools` in older plugin versions, `autoRecall: false` in newer ones. The agent keeps `honcho_reasoning` and calls it when it needs an answer.
- If you keep automatic recall: set `reasoningHeuristic: false`, `dialecticReasoningLevel: minimal`, `dialecticCadence` of 10 or more, and `dialecticDepth: 1`.
- Each profile reads its own `honcho.json` in that profile's Hermes home, under `hosts.<host>`. If `hermes honcho status` shows defaults, the plugin does not read the file that you edited. Check its `Config:` line in every profile.
- Restart the gateway after you change `honcho.json`.

## What Oren Stack does instead

- [hermes-honcho-memory](https://github.com/grantjayy/hermes-honcho-memory) never calls dialectic by itself. Each turn it makes plain search and context calls and injects one block of at most 8,000 characters: recent activity from the profile's other threads, facts that match the turn's search query, and peer-wide observations. The agent can still call `honcho_reasoning`.
- [hermes-query-expansion](https://github.com/grantjayy/hermes-query-expansion) writes that search query with one small fast model call per turn. The skill resolver uses the same query, so the call serves both.
- [Honcho Oren](https://github.com/grantjayy/honcho-oren) runs on your own machine. You pay the model providers directly and choose cheap models for the background work. Its rerank step makes the facts that match a query more accurate, so a small memory block is enough.
- One profile per area of life, not one agent per task. Each profile is one memory lane. Fewer, broader profiles cost less and remember more than many narrow agents.

## What still costs money

- The deriver: a model reads new messages in the background and saves facts.
- Dream: a periodic background pass that merges and checks facts (Oren runs it at most every 4 hours).
- Embeddings for every stored message and every search query.
- Any `honcho_reasoning` call that the agent makes on purpose.

The models and levels that Oren uses for each are in [defaults.md](defaults.md).
