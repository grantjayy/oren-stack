# Oren Stack

Oren Stack is a tuned setup of [Hermes Agent](https://github.com/NousResearch/hermes-agent) for one person who runs many agent threads at once. It gives each turn the right memory and the right skill, keeps the context small, and keeps the cost low.

It is the setup behind Oren, a personal agent that runs more than 25 parallel work threads a day across personal life, company operations, marketing and side projects.

**To set it up, give your agent this sentence:**

> Read https://github.com/grantjayy/oren-stack/blob/main/SETUP.md and set up my Hermes Agent the way it says. Ask me before each step that needs a key, money or a restart.

## What is different

1. **Memory that stays on topic and costs no model call per turn.** Each Hermes profile has its own memory lane. Every turn gets one budgeted memory block from search calls. No automatic dialectic (model) calls run, so memory does not grow your bill with every message.
2. **The right skill on every turn.** Stock Hermes lists every skill in the system prompt with a short description. With hundreds of skills, the agent often loads the wrong one. The skill resolver reads every skill in full, ranks them against each message, and shows the agent only the few that fit, or nothing.
3. **A search query that understands "that".** A small fast model rewrites each message into one standalone search query ("do that again" becomes what "that" was). Memory lookups use it.
4. **Long sessions that keep their facts.** Lossless context management (LCM) summarizes old turns into a searchable tree instead of dropping them. The agent can expand any summary back to the exact source.
5. **A short tool list.** Rarely used tools stay out of the request. The agent finds them with `tool_search` when it needs them.
6. **A safe, compact shell.** A guard blocks destructive commands before they run. A filter shortens command output before the model reads it.
7. **One configuration for many profiles on many machines.** A small compiler builds every profile's `config.yaml` and `SOUL.md` from one set of layered files.
8. **One SOUL that makes the agent an operator.** The agent owns the outcome, plans before it builds, asks only for real decisions, and writes short, plain messages.

## Models and settings

Oren runs these models today. [docs/defaults.md](docs/defaults.md) has every route with its reasoning level and the reason for it, and [templates/config.yaml](templates/config.yaml) is the base configuration that the setup guide applies.

- **Main model:** Claude Opus 5.6, reasoning `high`, through the Claude subscription, with the window capped at 450,000 tokens.
- **Subagents:** the agent picks from a list of named routes. The default is GPT-6.3 Astra, `medium`, through [Codex Pooler](https://github.com/icoretech/codex-pooler), which pools ChatGPT subscriptions.
- **LCM summaries:** GPT-6.3 Astra, `low`, through the same Pooler. Claude Sonnet 5.6 and Grok 4.6 are the backups.
- **Search-query rewrite and thread titles:** `gpt-oss-120b` on Cerebras.
- **Memory server (Honcho Oren):** Voyage `voyage-4-large` embeddings. GPT-6.3 Astra (`high`) saves facts from each message and consolidates them in the background, through the Pooler. Muse Wonder (`high`) answers only when the agent calls `honcho_reasoning`. The public example runs the background work on OpenRouter instead.
- **Skill resolver:** Voyage `voyage-4-large` embeddings and `rerank-2.5`, then a TypeSafe `jev` relevance check.

Each subscription route (Claude, ChatGPT, SuperGrok) has a pay-as-you-go replacement on OpenRouter. The setup guide picks one for each account that you do not have.

## How it fits together

```mermaid
flowchart TB
    you([You on Discord, Slack or the CLI])

    subgraph gw[Hermes Agent Oren gateway]
        direction TB
        prof["Profile for this channel<br/>SOUL, settings, memory lane"]
        qx["Query expansion<br/>one search query"]
        mem["Memory plugin<br/>one memory block"]
        skr["Skill resolver<br/>top skills or none"]
        main["Main model turn<br/>SOUL + memory + skills<br/>+ short tool list"]
        shell["Shell: dcg blocks, rtk shortens"]
        lcm["LCM<br/>summarizes old turns"]
        sub["Subagents and Kanban workers"]
        prof --> qx
    prof --> skr
        qx --> mem
            mem --> main
        skr --> main
        main --> shell
        main --> sub
        main -. context near 380k .-> lcm
    end

    claude[["Claude subscription<br/>Opus 5.6"]]
    pooler[["Codex Pooler<br/>pool of ChatGPT subscriptions<br/>GPT-6.3 Astra"]]
    grok[["SuperGrok<br/>X search, backup summaries"]]
    cerebras[["Cerebras<br/>gpt-oss-120b"]]
    voyage[["Voyage + TypeSafe<br/>embeddings, rerank, relevance check"]]
    honcho[("Honcho Oren<br/>memory server")]
    orouter[["OpenRouter<br/>pay-as-you-go routes"]]
    fleet["Fleet compiler (optional)<br/>builds each profile's<br/>config.yaml and SOUL.md"]

    you --> prof
    qx --> cerebras
    mem <--> honcho
    honcho --> pooler
    honcho -. backup .-> orouter
    honcho --> voyage
    skr --> voyage
    main <--> claude
    sub <--> pooler
    lcm --> pooler
    lcm -. backup .-> grok
    fleet -. builds .-> prof
```

What happens on one message:

1. **Profile.** The gateway picks the profile for the channel (`gateway.profile_routes`). The profile sets the SOUL, the settings and the memory lane.
2. **Search query.** Query expansion asks a small fast model (`gpt-oss-120b` on Cerebras) to rewrite the message into one standalone search query, using the earlier turns.
3. **Memory.** The memory plugin sends that query to Honcho Oren and gets three things back: recent activity from the profile's other threads, facts that match the query, and observations about the user. It injects them as one block of at most 8,000 characters. No model runs for this step.
4. **Skills.** The skill resolver reads the message itself. A TypeSafe decision model (Jev) judges every skill by its name and description while Voyage embeddings search the full text. Jev then reads the best candidates and keeps the ones that fit. The agent sees only the top few, or none. The SOUL tells it to load a skill before it does the work that the skill covers.
5. **The turn.** The main model (Claude Opus 5.6) answers with the SOUL, the memory block, the skills and a short tool list. Tools that it rarely needs stay out of the request; it finds them with `tool_search`.
6. **Shell.** Every shell command passes dcg first, which blocks destructive commands. rtk then shortens the output before the model reads it.
7. **Delegation.** Short side tasks go to subagents. The agent picks the model route for each one. Long or parallel work goes to Kanban workers: other Hermes profiles that run in the background.
8. **After the turn.** The memory plugin writes the turn to Honcho. Honcho saves facts from it in the background with GPT-6.3 Astra through Codex Pooler, and from time to time merges and checks those facts (a "dream").
9. **Long threads.** When a thread reaches about 380,000 tokens, LCM summarizes the oldest turns with GPT-6.3 Astra into a searchable tree. The agent can expand any summary back to the exact messages.

All of these settings live in one configuration file per profile. [templates/config.yaml](templates/config.yaml) is Oren's base file. With many profiles or machines, the fleet compiler builds every profile's file and SOUL from one set of layered sources.

## The pieces

Core and servers:

- [hermes-agent-oren](https://github.com/grantjayy/hermes-agent-oren): Hermes Agent with a small set of fixes and hooks that the plugins below use. It merges upstream twice a day and adds a change only when upstream will likely add it too, or when a bug cannot wait. Use it for this setup instead of upstream Hermes Agent.
- [honcho-oren](https://github.com/grantjayy/honcho-oren): Honcho memory server with better retrieval (Voyage embeddings and rerank, filtered vector search that recovers more matches) and our model settings as defaults.

Plugins:

- [hermes-honcho-memory](https://github.com/grantjayy/hermes-honcho-memory): the memory provider. One memory lane per profile, no automatic dialectic calls.
- [hermes-skill-resolver](https://github.com/grantjayy/hermes-skill-resolver): ranks skills for each message and adds the `skill_query` tool.
- [hermes-query-expansion](https://github.com/grantjayy/hermes-query-expansion): the shared search query for each turn.
- [hermes-lcm](https://github.com/grantjayy/hermes-lcm): lossless context management. Our fork of [upstream](https://github.com/stephenschoettler/hermes-lcm) adds fixes for many chats at once and summaries written ahead of time.
- [plugins/codex-pooler-websocket](plugins/codex-pooler-websocket): keeps each chat on one Codex Pooler connection.
- [plugins/rtk-direct-calls](plugins/rtk-direct-calls): shortens the output of direct commands only, so that scripts get the full output.
- [advanced-delegation](https://github.com/NousResearch/hermes-official-plugins/tree/main/advanced-delegation) (official): named model routes for subagents.
- [hermes-model-shortcut](https://github.com/grantjayy/hermes-model-shortcut): start a thread on any model with `!m <alias> <prompt>`.
- [hermes-thread-mark](https://github.com/grantjayy/hermes-thread-mark): `/mark` puts priority emoji on Discord thread names.
- [hermes-parakeet-transcription](https://github.com/grantjayy/hermes-parakeet-transcription): local speech-to-text for voice messages.
- [hermes-browser-credentials](https://github.com/grantjayy/hermes-browser-credentials): logs in to websites from a KeePass database. Passwords never enter the model's context.
- [hermes-research-sources](https://github.com/grantjayy/hermes-research-sources): YouTube, Reddit and Meta post research tools.

Tools:

- [hermes-fleet-compiler](https://github.com/grantjayy/hermes-fleet-compiler): builds every profile's configuration and SOUL from one set of files.
- [dcg](https://github.com/Dicklesworthstone/destructive_command_guard): blocks destructive shell commands.
- [rtk](https://github.com/rtk-ai/rtk): shortens command output before the model reads it.
- [Codex Pooler](https://github.com/icoretech/codex-pooler): one endpoint and key for a pool of ChatGPT subscriptions. Oren sends all its GPT traffic through it.
- [GBrain](https://github.com/garrytan/gbrain): a searchable library of notes, old chats, mail and decisions.

Optional:

- [hermes-claude-pooled](https://github.com/grantjayy/hermes-claude-pooled): the Claude subscription provider for a pool of accounts behind [CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI). Oren runs it. For one account and Hermes alone, the upstream plugin is simpler.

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
