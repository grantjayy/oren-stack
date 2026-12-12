# Oren Stack

Oren Stack is a tuned setup of [Hermes Agent](https://github.com/NousResearch/hermes-agent) for one person who runs many agent threads at once. It gives each turn the right memory and the right skill, keeps the context small, and keeps the cost low.

It is the setup behind Oren, a personal agent that runs more than 25 parallel work threads a day across personal life, company operations, marketing and side projects.

**To set it up, give your agent this sentence:**

> Read https://github.com/grantjayy/oren-stack/blob/main/SETUP.md and set up my Hermes Agent the way it says. Ask me before each step that needs a key, money or a restart.

## What is different

1. **Memory that stays on topic and costs no model call per turn.** Each Hermes profile has its own memory lane. Every turn gets one budgeted memory block from search calls. No automatic dialectic (model) calls run, so memory does not grow your bill with every message.
2. **The right skill on every turn.** Stock Hermes lists every skill in the system prompt with a short description. With hundreds of skills, the agent often loads the wrong one. The skill resolver reads every skill in full, ranks them against each message, and shows the agent only the few that fit, or nothing.
3. **One search query that every consumer shares.** A small fast model rewrites each message into one standalone search query ("do that again" becomes what "that" was). Memory and skills both use it.
4. **Long sessions that keep their facts.** Lossless context management (LCM) summarizes old turns into a searchable tree instead of dropping them. The agent can expand any summary back to the exact source.
5. **A short tool list.** Rarely used tools stay out of the request. The agent finds them with `tool_search` when it needs them.
6. **A safe, compact shell.** A guard blocks destructive commands before they run. A filter shortens command output before the model reads it.
7. **One configuration for many profiles on many machines.** A small compiler builds every profile's `config.yaml` and `SOUL.md` from one set of layered files.
8. **One SOUL that makes the agent an operator.** The agent owns the outcome, plans before it builds, asks only for real decisions, and writes short, plain messages.

## Models and settings

Oren runs these models today. [docs/defaults.md](docs/defaults.md) has every route with its reasoning level and the reason for it, and [templates/config.yaml](templates/config.yaml) is the base configuration that the setup guide applies.

- **Main model:** Claude Opus 5.5, reasoning `medium`, with the context window capped at 450,000 tokens.
- **Subagents:** GPT-6.3 Astra, `medium`.
- **LCM summaries:** Grok 4.6, `medium`, with a 1,000,000-token window.
- **Search-query rewrite and thread titles:** `gpt-oss-120b` on Cerebras.
- **Memory server (Honcho Oren):** Voyage `voyage-4-large` embeddings. Muse Spark 1.2 (`medium`) saves facts from each message. Muse Wonder (`high`) answers only when the agent calls `honcho_reasoning`. Background consolidation uses Muse Spark 1.3 and GPT-6 Luna, both `high`.
- **Skill resolver:** Voyage `voyage-4-large` embeddings and `rerank-2.5`, then a TypeSafe `jev` relevance check.

Each subscription route (Claude, ChatGPT, SuperGrok) has a pay-as-you-go replacement on OpenRouter. The setup guide picks one for each account that you do not have.

## How it fits together

```mermaid
flowchart TB
    you([You on Discord, Slack or the CLI])

    subgraph gw[Hermes Agent Oren gateway]
        direction TB
        prof["Profiles: one per area of life<br/>(personal, work, side projects)<br/>same SOUL and settings, separate memory"]
        turn["Each turn"]
        qx["Query expansion<br/>one shared search query"]
        mem["Honcho memory plugin<br/>one budgeted memory block"]
        skr["Skill resolver<br/>top skills for this message"]
        lcm["LCM<br/>lossless long-session context"]
        ts["Tool search<br/>rare tools on demand"]
        shell["Shell: dcg guard + rtk filter"]
        prof --> turn
        turn --> qx
        qx --> mem
        qx --> skr
        turn --> lcm
        turn --> ts
        turn --> shell
    end

    honcho[("Honcho Oren<br/>self-hosted memory server")]
    models[["Model providers<br/>subscriptions and APIs"]]
    fleet["Fleet compiler<br/>one source for every profile's<br/>config.yaml and SOUL.md"]

    you --> prof
    mem <--> honcho
    turn <--> models
    fleet -. builds .-> prof
```

## The pieces

Core and servers:

- [hermes-agent-oren](https://github.com/grantjayy/hermes-agent-oren): Hermes Agent with a small set of fixes and hooks that the plugins below use. It follows upstream closely.
- [honcho-oren](https://github.com/grantjayy/honcho-oren): Honcho memory server with better retrieval (Voyage embeddings and rerank, filtered vector search that recovers more matches) and our model settings as defaults.

Plugins:

- [hermes-honcho-memory](https://github.com/grantjayy/hermes-honcho-memory): the memory provider. One memory lane per profile, no automatic dialectic calls.
- [hermes-skill-resolver](https://github.com/grantjayy/hermes-skill-resolver): ranks skills for each message and adds the `skill_query` tool.
- [hermes-query-expansion](https://github.com/grantjayy/hermes-query-expansion): the shared search query for each turn.
- [hermes-lcm](https://github.com/stephenschoettler/hermes-lcm): lossless context management (upstream, unchanged).
- [hermes-model-shortcut](https://github.com/grantjayy/hermes-model-shortcut): start a thread on any model with `!m <alias> <prompt>`.
- [hermes-thread-mark](https://github.com/grantjayy/hermes-thread-mark): `/mark` puts priority emoji on Discord thread names.
- [hermes-parakeet-transcription](https://github.com/grantjayy/hermes-parakeet-transcription): local speech-to-text for voice messages.
- [hermes-browser-credentials](https://github.com/grantjayy/hermes-browser-credentials): logs in to websites from a KeePass database. Passwords never enter the model's context.
- [hermes-research-sources](https://github.com/grantjayy/hermes-research-sources): YouTube, Reddit and Meta post research tools.

Tools:

- [hermes-fleet-compiler](https://github.com/grantjayy/hermes-fleet-compiler): builds every profile's configuration and SOUL from one set of files.
- [dcg](https://github.com/Dicklesworthstone/destructive_command_guard): blocks destructive shell commands.
- [rtk](https://github.com/rtk-ai/rtk): shortens command output before the model reads it.

Optional:

- [hermes-claude-pooled](https://github.com/grantjayy/hermes-claude-pooled): the Claude subscription provider for a pool of accounts behind [CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI). Use it only for high-volume subscription use. Everyone else uses the upstream plugin.

## Documents

- [SETUP.md](SETUP.md): step-by-step setup for your agent.
- [docs/defaults.md](docs/defaults.md): the models, reasoning levels and settings that Oren runs today.
- [templates/config.yaml](templates/config.yaml): Oren's base Hermes configuration, without personal data.
- [docs/profiles-and-machines.md](docs/profiles-and-machines.md): profiles, gateways and machines.
- [docs/memory-cost.md](docs/memory-cost.md): why Honcho can cost a lot, and how to keep it cheap.
- [docs/fleet-and-soul.md](docs/fleet-and-soul.md): the fleet compiler and the SOUL template.
- [templates/SOUL.md](templates/SOUL.md): the SOUL template.

## Contributing

Grant Jordan maintains Oren Stack and every repository above. Pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
