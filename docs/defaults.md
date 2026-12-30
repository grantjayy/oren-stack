# Defaults: what Oren runs today

This page lists the models, reasoning levels and settings that Oren runs now, and why. [templates/config.yaml](../templates/config.yaml) holds the same values as a configuration file that [SETUP.md](../SETUP.md) merges into a new install. Honcho Oren's `config.toml.example` holds the memory server's values. When Oren changes a model or a reasoning level, this page and those files change in the same week.

Last checked: 2026-12-30.

"Subscription" below means a flat-rate plan (Claude Max, ChatGPT Pro, SuperGrok) reached through a local proxy. When you have no such plan, use the same model through its vendor API or through OpenRouter.

## Agent models

- **Main model (every turn):** Claude Opus 5.6 (`claude-opus-5-6[1m]`), reasoning `high`, through the Claude subscription. Context window capped at 450,000 tokens, so that a long session compacts earlier.
- **Subagents (`delegate_task`):** a list of named routes (plugin `advanced-delegation`). The agent picks one for each task: GPT-6.2 Sol, Claude Sonnet 5.6, GPT-6.3 Astra, Claude Opus 5.6, Claude Fable 5.2, or Muse Ember 1.1 for cheap reading. Default: GPT-6.3 Astra, `medium`, through [Codex Pooler](https://github.com/icoretech/codex-pooler), with the window capped at 272,000 tokens.
- **LCM summaries and compression (auxiliary `compression`):** GPT-6.3 Astra, reasoning `low`, through Codex Pooler. When it fails: Claude Sonnet 5.6, then Grok 4.6.
- **Search query rewrite (auxiliary `memory_query_rewrite`):** `gpt-oss-120b` on Cerebras, no reasoning setting, timeout 4 seconds. Backup: DeepSeek V4.1 Flash, 5 seconds. Oren reaches the backup through Fireworks; the template uses OpenRouter.
- **Thread titles (auxiliary `title_generation`):** `gpt-oss-120b` on Cerebras, reasoning `low`.
- **Image generation:** `gpt-image-2-high` through Codex Pooler.
- **Video generation:** `grok-imagine-video-1.5-preview` through xAI.
- **X search:** Grok 4.7 (`grok-4.7`), reasoning `high`.
- **Text to speech:** OpenAI, default voice.
- **Speech to text:** Parakeet TDT 0.6B v2, local, on the CPU.
- **Web search and extract:** Exa for search, Firecrawl for extract.

Model aliases in the base configuration, for `/model` and `!m` (each with its reasoning level):

- `opus56`: Claude Opus 5.6, `high`. `opus56-medium`: `medium`. `opus56-max`: `max`.
- `opus55`: Claude Opus 5.5, `medium`.
- `sonnet56`: Claude Sonnet 5.6, `high`.
- `fable52`: Claude Fable 5.2, `xhigh`. The Claude windows are capped at 450,000 tokens, so that LCM compacts at about 380,000.
- `sol62`: GPT-6.2 Sol, `medium`.
- `astra63-medium`: GPT-6.3 Astra, `medium`. `astra63`: `high`. `astra63-xhigh`: `xhigh`.
- `grok47`: Grok 4.7, `high`.
- `carbon4`: Gemini 4 Carbon, `high`.
- `quick`: DeepSeek V4.1 Flash on OpenRouter (Together only), `high`.

## Memory server (Honcho Oren)

- **Embeddings:** Voyage `voyage-4-large`, 1,024 dimensions.
- **Deriver (saves facts from new messages):** GPT-6.3 Astra, reasoning `high`, through Codex Pooler, 32 workers. Fallback: Grok 4.3, `medium`. The public example uses Muse Spark 1.2 on OpenRouter, which needs no ChatGPT subscription.
- **Dialectic (only when the agent calls `honcho_reasoning`), every level from `minimal` to `max`:** Muse Wonder 1.0, reasoning `high`. Oren uses Meta's Contributor mode, which has no public pay-as-you-go API. The public example uses Standard mode on OpenRouter. Fallbacks: `gpt-oss-120b` on Cerebras for `minimal` and `low` (the public example runs it on OpenRouter), Grok 4.3 `medium` for `medium`, GPT-5.5 for `high` (`medium`) and `max` (`high`).
- **Dream (background consolidation):** on, type `omni`, after at least 50 new facts, at most every 4 hours, after 60 idle minutes. Deduction: GPT-6.3 Astra, `high`. Induction: GPT-6.1 Terra, `medium`. Both through Codex Pooler. The public example uses Muse Spark 1.3 and GPT-6 Luna on OpenRouter.
- **Session summaries:** off. The memory plugin does not use them.
- **Peer card:** on.

The pay-as-you-go file is `config.toml.example` in [honcho-oren](https://github.com/grantjayy/honcho-oren).

### Honcho through Codex Pooler

To run the background work on a ChatGPT subscription, replace these sections in Honcho's `config.toml`. Put a Pool API key in Honcho's `.env` as `CODEX_POOLER_API_KEY`.

```toml
[deriver.model_config]
transport = "openai"
model = "gpt-6.3-astra"
thinking_effort = "high"
max_output_tokens = 16000

[deriver.model_config.overrides]
base_url = "http://host.docker.internal:4000/v1"
api_key_env = "CODEX_POOLER_API_KEY"
provider_params = { extra_headers = { "x-forwarded-proto" = "https" } }

[dream.deduction_model_config]
transport = "openai"
model = "gpt-6.3-astra"
thinking_effort = "high"

[dream.deduction_model_config.overrides]
base_url = "http://host.docker.internal:4000/v1"
api_key_env = "CODEX_POOLER_API_KEY"
provider_params = { extra_headers = { "x-forwarded-proto" = "https" } }

[dream.induction_model_config]
transport = "openai"
model = "gpt-6.1-terra"
thinking_effort = "medium"

[dream.induction_model_config.overrides]
base_url = "http://host.docker.internal:4000/v1"
api_key_env = "CODEX_POOLER_API_KEY"
provider_params = { extra_headers = { "x-forwarded-proto" = "https" } }
```

- Keep the example's `[deriver.model_config.fallback]` sections, so that memory still works when the subscription runs out.
- On Linux, a container finds `host.docker.internal` only when `docker-compose.yml` has `extra_hosts: ["host.docker.internal:host-gateway"]` under both `api` and `deriver`.
- The Pooler must listen on `127.0.0.1` for Hermes and on the Docker bridge for Honcho, and on nothing else. A firewall such as `ufw` does not block a port that Docker publishes, so limit the port itself. Put this in the Pooler's `docker-compose.override.yml`: under `services.app.ports`, use `!override` with `127.0.0.1:4000:4000` and `172.17.0.1:4000:4000`.
- The image contains `config.toml`. Build it again after each change: `docker compose up -d --build`.

## Memory plugin (hermes-honcho-memory)

- `reasoning_level: low` (the default level when the agent calls `honcho_reasoning`).
- `timeout: 8` seconds for automatic recall and writes. `tool_timeout: 300` seconds for the agent's own memory tools.
- Automatic recall: one block of at most 8,000 characters per turn. No dialectic call.
- `memory.memory_char_limit: 8000` for the built-in memory notes.

## Skill resolver (hermes-skill-resolver)

- Embeddings: Voyage `voyage-4-large`. `semantic.min_score: 0.45`, `semantic.top_k: 5`.
- Rerank: on, Voyage `rerank-2.5`, pool of 40 documents, floor 0.5.
- Relevance check: on, TypeSafe Jev. The plugin's README lists its current model and limits.

## Context (LCM)

- `context.engine: lcm`.
- `lcm.context_threshold: 0.85` (compacts at about 380,000 tokens of a 450,000-token window).
- `lcm.summary_reasoning_effort: high` (for the backup models), `lcm.expansion_reasoning_effort: medium`.
- `lcm.prepare_ahead_enabled: true`: summaries are written in the background before the window is full.
- `lcm.kept_user_messages_max_tokens: 20000`: the user's own recent messages stay word for word.
- `compression.max_attempts: 10`, `compression.context_timeout_seconds: 900`.

## Other settings that matter

- `prompt_caching.cache_ttl: 1h`.
- `display.busy_input_mode: steer`: a message sent while the agent works steers the current turn.
- Tool progress off on Discord, Slack and Telegram: only final replies post.
- `group_sessions_per_user: true`.
- `code_execution.max_session_kernels: 32`.
- `delegation.child_timeout_seconds: 3600`.
- `kanban.auto_decompose: false`.
- `curator.enabled: false`: skills change only through `skill_manage`.
- dcg hook timeout 10 seconds (must stay below `plugins.hook_callback_timeout`, 30 by default).
- Tool search: `listing_max_tokens: 1000`. Deferred: computer use, session search, image generation, todo list, process and cron management, desktop and preview tools, Kanban tools, browser vault and `browser_exec`, `skill_manage`, `skills_list`, `memory`, `vision_analyze`, `text_to_speech`, `delegate_task`, the web, file and browser tools, all `lcm_*` tools, and every `honcho_*` tool except `honcho_search`. Listed by name: `lcm`, `hermes-honcho-memory`, `kanban`, `delegation`, `session_search`, `memory`, `web`, `vision`, `skills`, `terminal`, `browser`.

## For maintainers: keep this page current

When you change a model, a provider or a reasoning level for the main agent, a subagent route, an auxiliary route, LCM, the skill resolver, or Honcho, update this page and the matching example configuration in the same change: `templates/config.yaml` for Hermes, or `config.toml.example` in Honcho Oren for the memory server. Update the "Last checked" date in each.
