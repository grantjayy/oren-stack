# Defaults: what Oren runs today

This page lists the models, reasoning levels and settings that Oren runs now, and why. [templates/config.yaml](../templates/config.yaml) holds the same values as a configuration file that [SETUP.md](../SETUP.md) merges into a new install. Honcho Oren's `config.toml.example` holds the memory server's values. When Oren changes a model or a reasoning level, this page and those files change in the same week.

Last checked: 2026-12-12.

"Subscription" below means a flat-rate plan (Claude Max, ChatGPT Pro, SuperGrok) reached through a local proxy. When you have no such plan, use the same model through its vendor API or through OpenRouter.

## Agent models

- **Main model (every turn):** GPT-6.3 Astra (`gpt-6.3-astra`), reasoning `high`, through [Codex Pooler](https://github.com/icoretech/codex-pooler) in front of several ChatGPT subscriptions. Context window capped at 272,000 tokens, so that a long session compacts earlier and uses fewer subscription tokens.
- **Subagents (`delegate_task`):** GPT-6.3 Astra (`gpt-6.3-astra`), reasoning `medium`, through the same Codex Pooler route and window cap. The aliases `astra63-medium`, `astra63`, `astra63-xhigh` and `sol62` use the same route.
- **LCM summaries and compression (auxiliary `compression`):** Grok 4.6 (`grok-4.6`), reasoning `medium`, through the SuperGrok subscription (`xai-oauth`). Context length 1,000,000.
- **Search query rewrite (auxiliary `memory_query_rewrite`):** `gpt-oss-120b` on Cerebras, no reasoning setting, timeout 10 seconds. Fallback: `gemma-4-31b-it` on Cerebras.
- **Thread titles (auxiliary `title_generation`):** `gpt-oss-120b` on Cerebras, reasoning `low`.
- **Image generation:** `gpt-image-2-high` through the ChatGPT subscription (`openai-codex`).
- **Video generation:** `grok-imagine-video-1.5-preview` through xAI.
- **X search:** Grok 4.7 (`grok-4.7`), reasoning `high`.
- **Text to speech:** OpenAI, default voice.
- **Speech to text:** Parakeet TDT 0.6B v2, local, on the CPU.
- **Web search and extract:** Exa for search, Firecrawl for extract.

Model aliases in the base configuration, for `/model` and `!m` (each with its reasoning level):

- `opus55`: Claude Opus 5.5, `medium`. `opus55-low`: `low`. `opus55-xhigh`: `xhigh`.
- `sonnet55`: Claude Sonnet 5.5, `medium`.
- `fable52`: Claude Fable 5.2, `xhigh`. Opus and Fable windows are capped at 450,000 tokens, so that LCM compacts at about 400,000.
- `sol62`: GPT-6.2 Sol, `medium`.
- `astra63-medium`: GPT-6.3 Astra, `medium`. `astra63`: `high`. `astra63-xhigh`: `xhigh`.
- `grok47`: Grok 4.7, `high`.
- `neon4`: Gemini 4 Neon, `xhigh`.
- `quick`: DeepSeek V4.1 Flash on OpenRouter (Together only), `high`.

## Memory server (Honcho Oren)

- **Embeddings:** Voyage `voyage-4-large`, 1,024 dimensions.
- **Deriver (saves facts from new messages):** Muse Spark 1.2, reasoning `medium`, 32 workers. Fallback: Grok 4.3, `medium`.
- **Dialectic (only when the agent calls `honcho_reasoning`), every level from `minimal` to `max`:** Muse Wonder 1.0, reasoning `high`. Oren uses Meta's Contributor mode, which has no public pay-as-you-go API. The public example uses Standard mode on OpenRouter. Fallbacks: `gpt-oss-120b` on Cerebras for `minimal` and `low` (the public example runs it on OpenRouter), Grok 4.3 `medium` for `medium`, GPT-5.5 for `high` (`medium`) and `max` (`high`).
- **Dream (background consolidation):** on, type `omni`, after at least 50 new facts, at most every 4 hours, after 60 idle minutes. Deduction: Muse Spark 1.3, `high`. Induction: GPT-6 Luna, `high`.
- **Session summaries:** off. The memory plugin does not use them.
- **Peer card:** on.

The exact file is `config.toml.example` in [honcho-oren](https://github.com/grantjayy/honcho-oren).

## Memory plugin (hermes-honcho-memory)

- `reasoning_level: low` (the default level when the agent calls `honcho_reasoning`).
- `timeout: 8` seconds for automatic recall and writes. `tool_timeout: 300` seconds for the agent's own memory tools.
- Automatic recall: one block of at most 8,000 characters per turn. No dialectic call.
- `memory.memory_char_limit: 8000` for the built-in memory notes.

## Skill resolver (hermes-skill-resolver)

- Embeddings: Voyage `voyage-4-large`. `semantic.min_score: 0.45`, `semantic.top_k: 5`.
- Rerank: on, Voyage `rerank-2.5`, pool of 40 documents, floor 0.5.
- Relevance check: on, TypeSafe `jev-1.13.0`, 6 candidates, floor 0.4, 2-second budget.

## Context (LCM)

- `context.engine: lcm`.
- `lcm.context_threshold: 0.8823529412` (compacts at about 400,000 tokens of a 450,000-token window).
- `lcm.summary_reasoning_effort: medium`, `lcm.expansion_reasoning_effort: medium`.
- `compression.max_attempts: 10`, `compression.context_timeout_seconds: 900`.

## Other settings that matter

- `prompt_caching.cache_ttl: 1h`.
- `display.busy_input_mode: steer`: a message sent while the agent works steers the current turn.
- Tool progress off on Discord and Slack: only final replies post.
- `group_sessions_per_user: true`.
- `code_execution.max_session_kernels: 16`.
- `delegation.child_timeout_seconds: 3600`.
- `kanban.auto_decompose: false`.
- `curator.enabled: false`: skills change only through `skill_manage`.
- dcg hook timeout 10 seconds (must stay below `plugins.hook_callback_timeout`, 30 by default).
- Tool search: `listing_max_tokens: 1000`. Deferred: computer use, session search, image generation, todo list, process and cron management, desktop and preview tools, Kanban tools, browser vault and `browser_exec`, `skill_manage`, `skills_list`, `memory`, `vision_analyze`, `text_to_speech`, `delegate_task`, all `honcho_*` and all `lcm_*` tools. Listed by name: `lcm`, `hermes-honcho-memory`, `kanban`, `delegation`, `session_search`, `memory`, `web`, `vision`, `skills`, `terminal`, `browser`.

## For maintainers: keep this page current

When you change a model, a provider or a reasoning level for the main agent, a subagent route, an auxiliary route, LCM, the skill resolver, or Honcho, update this page and the matching example configuration in the same change: `templates/config.yaml` for Hermes, or `config.toml.example` in Honcho Oren for the memory server. Update the "Last checked" date in each.
