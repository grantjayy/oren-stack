# Oren Stack setup (instructions for an agent)

You are an agent that sets up Oren Stack for your user. The goal is a Hermes Agent that runs like Oren: the same core, plugins, models, reasoning levels and settings, adapted to the accounts and keys that your user has. Follow the phases in order. Each phase ends with a check. Do not go to the next phase until the check passes.

The result is a general-purpose agent, not only for coding. It runs on a messaging platform (Discord or Slack) or in the terminal, with one profile for each area of the user's life.

Where each value comes from:

- [templates/config.yaml](templates/config.yaml): Oren's base configuration. Every setting that Oren runs, without personal data. Phase 2 merges it into the user's configuration.
- [docs/defaults.md](docs/defaults.md): each model and reasoning level that Oren uses, and why. That includes the memory server (Honcho Oren), LCM and the skill resolver.
- [templates/SOUL.md](templates/SOUL.md): the SOUL template (Phase 7).

## Rules for you

- Ask the user before any step that needs a key, an account, money, or a gateway restart. Batch your questions: ask for all keys of a phase at once.
- Put secrets only in the profile's `.env` file (or with `hermes config set`, which routes secrets there). Never put a secret in `config.yaml`, in a repository, or in a chat message.
- Use Oren's values from `templates/config.yaml` and `docs/defaults.md` unless the user wants something else. Change only what the user's accounts force you to change (Phase 2b), and tell the user each change.
- Make each later configuration change with `hermes config set <key> <value>` or by editing the profile's `config.yaml` (`hermes config path` prints its path). After a change, read the value back with `hermes config get <key>`. For plugin keys (`lcm.*`, `hermes-honcho-memory.*`), `hermes config set` warns that the key is not recognized. The warning is expected: add `--force`.
- Your shell has no terminal (TTY), so use the non-interactive commands below. `hermes setup` and bare `hermes plugins` need a terminal; use `hermes config set` and `hermes plugins list`.
- Hermes loads plugins when the gateway starts. After a phase installs a plugin, restart the gateway before you run the check (see "Restart the gateway" below). Ask the user once, at the start, whether you may restart it during setup.
- When a check fails, read the log (`~/.hermes/logs/`) and fix the cause. Do not skip the check.
- Optional phases are marked. Ask the user whether they want each one.

### Restart the gateway

- With a service manager (systemd on Linux, launchd on macOS): `hermes gateway restart`. It returns when the new gateway runs.
- Without one (for example in a container): `hermes gateway restart` runs the new gateway in the foreground and does not return. Start it in the background: `nohup hermes gateway restart > ~/.hermes/logs/gateway-restart.log 2>&1 &`. Then check `hermes gateway status`.

## Phase 0: Decide the layout with the user

Ask the user:

1. Which messaging platform: Discord, Slack, or the terminal only?
2. Which areas of life get their own profile? Suggest one profile per area where the work rarely overlaps, for example `default` (personal), `work`, and `projects`. Each profile gets separate memory, so recalled memory stays on topic. Keep the number small. See [docs/profiles-and-machines.md](docs/profiles-and-machines.md).
3. Which of these they have. Each one decides a model route in Phase 2b:
   - A Claude Pro or Max subscription (Oren's main model).
   - One or more ChatGPT Plus or Pro subscriptions (Oren's subagents, summaries, memory and images). Oren pools several through Codex Pooler (Phase 2c).
   - A SuperGrok subscription (Oren's X search and a backup for summaries).
   - An OpenRouter key: the pay-as-you-go replacement for each subscription above. The memory server needs it too.
   - Keys for Cerebras, Voyage AI, TypeSafe, Exa, Firecrawl, xAI, OpenAI and Gemini. Each later phase says which feature needs which key.
4. Whether they want to self-host the memory server (recommended, needs Docker) or use Honcho cloud.
5. The user's first name, so that the memory server keeps one memory of them across every platform.

Check: you have written answers to all five questions.

## Phase 1: Install Hermes Agent Oren

Hermes Agent Oren is upstream Hermes Agent plus a small set of fixes and hooks that the plugins below use. Use it for this setup, not upstream Hermes Agent. Before you install it, tell the user why:

- **It stays as close to upstream as possible.** The goal is not to diverge from upstream Hermes Agent. A job merges upstream `main` into the fork twice a day, and pushes the merge only when the fork's tests pass.
- **Its changes are few and targeted.** A change goes in only when it clearly improves Hermes Agent and upstream will likely add it later, or when it fixes a bug that cannot wait for an upstream fix. Each change uses the fewest lines that work.
- **Upstream wins.** When upstream ships the same outcome, the fork takes upstream's code and drops its own.
- **The plugins need it.** Some plugins in this stack use hooks that only the fork has, for example the shared search query (Phase 5c).

[docs/private-fork/feature-inventory.md](https://github.com/grantjayy/hermes-agent-oren/blob/main/docs/private-fork/feature-inventory.md) lists what the fork adds and what it expects from its plugins, one line each. A change that carries an upstream pull request names it, and says when the fork drops its copy. Read the list and summarize it for the user.

Install it with the upstream installer, pointed at the fork:

```bash
curl -fsSL https://raw.githubusercontent.com/grantjayy/hermes-agent-oren/main/scripts/install.sh \
  | HERMES_REPO_URL=https://github.com/grantjayy/hermes-agent-oren.git bash -s -- --channel main
```

On a Linux server without a desktop, add `--skip-computer-use` after `--channel main`. If Hermes Agent is already installed from upstream, ask the user before you replace it.

On a host with systemd or launchd, install the gateway service: `hermes gateway install`. The installer skips this step when it has no terminal. Set up the messaging platform (Discord or Slack) as the Hermes documentation says.

Check: `hermes --version` prints a version.

## Phase 2: Apply Oren's base configuration

### 2a. Merge the file

1. Back up the profile's configuration: `cp "$(hermes config path)" "$(hermes config path).before-oren-stack"`.
2. Deep-merge [templates/config.yaml](templates/config.yaml) into the file that `hermes config path` prints:
   - A map in the template merges key by key into the same map in the configuration.
   - A list or a plain value in the template replaces the value in the configuration.
   - Every key that the template does not name stays as it is.

   Use any YAML library. On Linux, `sudo apt-get install -y python3-yaml` gives `python3` one. Anywhere with `uv`, `uv run --with pyyaml python` works.
3. Set the user's name for memory: `hermes config set hermes-honcho-memory.user_peer_id <name> --force`. Use only letters, digits, `-` and `_`.
4. Set the user's IANA time zone, for example `hermes config set timezone America/New_York`.

### 2b. Adapt the model routes to the user's accounts

The template uses Oren's providers. For each route below, keep Oren's choice when the user has that account. Otherwise use the replacement. When the user has neither, remove the route's section, so that Hermes uses its default and nothing tries to sign in with a missing key. Tell the user each change.

- **Main model** (`model`, `model_overrides`, aliases `opus56*`, `opus55`, `sonnet56`, `fable52`). Oren: Claude Opus 5.6 at `high` through the Claude subscription. Install the Claude Code CLI (`curl -fsSL https://claude.ai/install.sh | bash`, version 2.1.354 or newer). Then use one of two plugins. They share the provider name, so the configuration is the same: the upstream plugin with Claude Code logged in (`hermes plugins install claude-subscription-directsdk`), or the CLIProxyAPI route that Oren runs (Phase 11). Replacement without a Claude subscription: `hermes config set OPENROUTER_API_KEY <key>`, then `model.provider openrouter` and `model.default anthropic/claude-opus-5.6`. Move the 450,000-token cap to `model_overrides.openrouter` for `anthropic/claude-opus-5.6`. Point the aliases at `openrouter` with `anthropic/claude-opus-5.6`, `anthropic/claude-opus-5.5`, `anthropic/claude-sonnet-5.6` and `anthropic/claude-fable-5.2`.
- **Subagents** (`delegation`, `providers.codex-pooler`, `providers.ember`, aliases `astra63*`, `sol62`). Oren: a list of named routes. The agent picks one for each subagent, and GPT-6.3 Astra at `medium` through Codex Pooler (Phase 2c) is the default. Remove each route in `delegation.backends.model_map.options` whose account the user does not have. `ember-high` costs money per use and needs `OPENROUTER_API_KEY`. With one ChatGPT account and no Pooler: set the provider of the GPT routes, `delegation.provider` and the aliases to `openai-codex`. With no ChatGPT account: use `openrouter` with `openai/gpt-6.3-astra` and `openai/gpt-6.2-sol`. Without the Pooler, remove `providers.codex-pooler` and its `model_overrides` entries.
- **Images** (`image_gen`). Oren: `gpt-image-2-high` through Codex Pooler. With a ChatGPT account and no Pooler, set `image_gen.provider openai-codex`, remove `image_gen.openai`, and sign in with `hermes auth add openai-codex --type oauth --no-browser`. Without a ChatGPT account, remove `image_gen`.
- **LCM summaries** (`auxiliary.compression`). Oren: GPT-6.3 Astra at `low` through Codex Pooler. Claude Sonnet 5.6 and Grok 4.6 take over when it fails. Remove each backup whose account the user does not have. Without a ChatGPT account, make Sonnet 5.6 the main entry: provider `claude-subscription-directsdk-experimental`, model `claude-sonnet-5-6`, and remove `extra_body`. Never leave this route on an account that does not work: LCM would then cut old messages without a summary.
- **X search and Grok** (`x_search`, alias `grok47`). Oren: Grok 4.7 through the SuperGrok subscription. Sign in with `hermes auth add xai-oauth --type oauth --no-browser`. Replacement: the alias on `openrouter` with `x-ai/grok-4.7`, and remove `x_search`.
- **Thread titles and the search-query rewrite** (`auxiliary.title_generation`, `auxiliary.memory_query_rewrite`). Oren: `gpt-oss-120b` on Cerebras. Needs `CEREBRAS_API_KEY`. The rewrite has a paid backup that needs `OPENROUTER_API_KEY`. Replacement: set both routes to provider `openrouter` and model `openai/gpt-oss-120b`, and remove `title_generation.base_url`.
- **Video** (`video_gen`): needs `XAI_API_KEY`. **Web search and extract** (`web`): needs `EXA_API_KEY` and `FIRECRAWL_API_KEY`. **Speech** (`tts`): needs `OPENAI_API_KEY`. **Alias `carbon4`**: needs `GEMINI_API_KEY`, or point it at `openrouter` with `google/gemini-4-carbon`. **Alias `quick`**: needs `OPENROUTER_API_KEY`.

### 2c. Codex Pooler (for ChatGPT subscriptions)

[Codex Pooler](https://github.com/icoretech/codex-pooler) is a self-hosted gateway. It holds the logins of one or more ChatGPT subscriptions and gives Hermes one API key and one endpoint. It picks an account with quota for each request, keeps a session on one account so the prompt cache works, and logs usage without storing prompts. Oren sends all its GPT traffic through it. Set it up when the user has a ChatGPT subscription and an always-on machine with Docker. With one account it still isolates the login; with several it adds their quotas together.

1. Deploy it with Docker Compose as its README says, on an always-on machine. The image tag is the bare version number: release `codex-pooler-v0.18.5` is image `0.18.5`. Limit the port as "Honcho through Codex Pooler" in [docs/defaults.md](docs/defaults.md) shows. Each Hermes machine must reach it: on the same machine at `http://localhost:4000/v1`, or over a private network.
2. In its web console, add each ChatGPT account, create a Pool, and create a Pool API key for Hermes.
3. `hermes config set CODEX_POOLER_API_KEY <pool key>`. If the address differs, `hermes config set providers.codex-pooler.base_url <address>/v1`.
4. Make the Pooler the only program that holds each account's ChatGPT login. A second login on the same account (for example the Codex CLI's own `codex login`) refreshes the same tokens, and the two log each other out. Point other tools, such as the Codex CLI, at the Pooler with their own Pool keys. The base configuration sets `auth.adopt_external_logins: false` so Hermes does not borrow those logins either.

Check: `hermes chat -q 'Reply with exactly: OK' --oneshot --provider codex-pooler -m gpt-6.3-astra` answers `OK`, and the Pooler's request log shows the request from `Hermes-Agent`.

Then install the plugin that keeps each chat on one Pooler connection:

```bash
hermes plugins install "grantjayy/oren-stack#plugins/codex-pooler-websocket" --enable
```

### 2d. Subagent routes

```bash
hermes plugins install advanced-delegation --enable
```

This official plugin gives `delegate_task` the named routes from `delegation.backends.model_map`. Without it, every subagent runs on `delegation.model`.

### 2e. Approvals

With `approvals.mode: off`, Hermes does not stop to ask before a risky command. Phase 3 installs dcg, which blocks destructive shell commands instead. Tell the user. If they want the approval prompts, remove the `approvals` section.

Check: `hermes config check` exits 0. `hermes config get model.default` prints the main model that you chose. A one-shot chat answers: `hermes chat -q 'Reply with exactly: OK' --oneshot`.

## Phase 3: Shell safety and short output

Install [dcg](https://github.com/Dicklesworthstone/destructive_command_guard) with the verified install recipe in its README, then run `dcg_install --easy-mode`. On Linux, install its tools first: `sudo apt-get install -y minisign python3-yaml`. Without PyYAML the installer cannot add the Hermes hook.

The installer adds a `pre_tool_call` shell hook to `config.yaml`. It rewrites the file without its comments and keeps a `.bak` copy. Make sure that the hook looks like this, with an absolute path and `timeout: 10`. The installer writes `timeout: 30`, so edit that line:

```yaml
hooks:
  pre_tool_call:
    - command: /absolute/path/to/dcg
      matcher: terminal
      timeout: 10
hooks_auto_accept: true
```

A hook timeout of 30 seconds or more makes Hermes block every tool for 60 seconds after one slow call. Keep it at 10.

Install [rtk](https://github.com/rtk-ai/rtk) (`brew install rtk`, or the install script in its README), then run `rtk init --agent hermes`. This adds the `rtk-rewrite` plugin, which rewrites shell commands such as `git status` to `rtk git status`, so the model reads a short summary instead of long output.

A script that the agent runs needs the full output. Install the small plugin that limits rtk to direct commands, then turn off rtk's own copy. The new plugin loads that copy itself:

```bash
hermes plugins install "grantjayy/oren-stack#plugins/rtk-direct-calls" --enable
hermes plugins disable rtk-rewrite
```

Restart the gateway.

Check: `dcg explain "git reset --hard"` reports a block. `hermes plugins list` shows `rtk-direct-calls` as enabled and `rtk-rewrite` as disabled. In a chat, ask the agent to run `git status` in any repository: the tool line shows `rtk git status`.

## Phase 4: Long sessions with LCM

Install the [hermes-lcm fork](https://github.com/grantjayy/hermes-lcm) that Oren runs: `git clone https://github.com/grantjayy/hermes-lcm ~/.hermes/plugins/hermes-lcm`, then its `scripts/install.sh`, then `hermes plugins enable hermes-lcm`. It is [upstream hermes-lcm](https://github.com/stephenschoettler/hermes-lcm) plus fixes for many chats at once and summaries that are written ahead of time. Two settings in the base configuration need it. The base configuration already holds its settings: `context`, `lcm`, `compression` and `auxiliary.compression`. Oren's `lcm.context_threshold` (0.85) compacts at about 380,000 tokens of a 450,000-token window.

Restart the gateway.

Check: `hermes config get context.engine` prints `lcm`, `~/.hermes/logs/agent.log` has `registered context engine: lcm`, and the agent can call `lcm_status`.

## Phase 5: Memory

### 5a. The memory server

Recommended: self-host [Honcho Oren](https://github.com/grantjayy/honcho-oren) with Docker Compose, as its README says. Its `config.toml.example` carries a complete pay-as-you-go setup. It needs two keys: `OPENROUTER_API_KEY` and `VOYAGE_API_KEY`.

With Codex Pooler (Phase 2c), move the background work to the ChatGPT subscription, as Oren does. See "Honcho through Codex Pooler" in [docs/defaults.md](docs/defaults.md). Do this before you import old chats, because each imported message is background work.

Alternative: Honcho cloud (`https://api.honcho.dev`) with a `HONCHO_API_KEY`. Read [docs/memory-cost.md](docs/memory-cost.md) first.

Check: the server answers on its URL (for a local server, `curl http://127.0.0.1:8000/health` returns `{"status":"ok"}`).

### 5b. The memory plugin

```bash
hermes plugins install grantjayy/hermes-honcho-memory --enable --yes-deps
```

The base configuration already holds its settings: `memory` and `hermes-honcho-memory`. Put `HONCHO_API_KEY` in the profile's `.env`. The plugin needs a value: without one it warns and Hermes keeps its built-in memory. With Honcho Oren's default (auth off, listening on `127.0.0.1`), any value works, for example `local`. If the user turns auth on, make a token as the Honcho Oren README says. For Honcho cloud, use the cloud key and set `hermes-honcho-memory.base_url` to `https://api.honcho.dev`.

### 5c. The shared search query

```bash
hermes plugins install grantjayy/hermes-query-expansion --enable --yes-deps
```

It uses the auxiliary route `memory_query_rewrite` (Phase 2b).

Restart the gateway.

Check: start a new chat and send two real questions. Then ask the agent to quote the "Memory completeness" receipt from its context. Each section's `source_status` is `ready` or `empty`. The top-level `status` reads `partial` when a section was trimmed to fit, which is normal.

## Phase 6: The skill resolver

```bash
hermes plugins install grantjayy/hermes-skill-resolver --enable --yes-deps
```

Its defaults are the settings that Oren runs, so it needs no configuration. It needs `VOYAGE_AI_API_KEY` in the profile's `.env` for embeddings and rerank. `TYPESAFE_AI_JEV_KEY` adds a relevance check. Without a key it falls back to a simpler mode and logs a warning. Follow its README for the rest.

Restart the gateway.

Check: in a chat, ask the agent to call `skill_query` with a task that one of the installed skills covers. The answer names that skill.

## Phase 7: The SOUL

Copy [templates/SOUL.md](templates/SOUL.md) to `~/.hermes/SOUL.md`. Fill in the placeholders with the user: their name, what the agent may do without asking, and how they want messages written. Remove the comment at the top. Keep the rest.

Check: ask the agent "What may you do without asking me?" It answers from the SOUL.

## Phase 8 (optional): More plugins

Ask the user which of these they want:

- `grantjayy/hermes-model-shortcut`: start a thread on another model with `!m <alias> <prompt>`. It uses the aliases from Phase 2.
- `grantjayy/hermes-thread-mark`: `/mark` priority emoji on Discord thread names.
- `grantjayy/hermes-parakeet-transcription`: local speech-to-text for voice messages.
- `grantjayy/hermes-browser-credentials`: website logins from a KeePass database.
- `grantjayy/hermes-research-sources`: YouTube, Reddit and Meta post research tools.

Install each with `hermes plugins install <repo> --enable --yes-deps` and follow its README. Restart the gateway, then run the check in each README.

## Phase 9: Profiles

Create the profiles from Phase 0 now, after every plugin is installed, so that each profile gets all of them. Clone the configuration so that every profile gets the same settings and SOUL:

```bash
hermes profile create work --clone
```

To add a plugin to a profile later, run the install in that profile: `hermes -p <profile> plugins install <repo> --enable --yes-deps`.

Each profile name becomes its own memory lane in Honcho. Route each Discord channel or Slack channel to its profile with `gateway.profile_routes` (see [docs/profiles-and-machines.md](docs/profiles-and-machines.md)).

Check: `hermes profile list` lists every profile. On a messaging platform, send a message in each routed channel and ask the agent which profile it runs in. In the terminal, `hermes -p <profile> chat -q 'Reply with exactly: OK' --oneshot` answers for each profile.

## Phase 10 (optional): Many profiles on many machines

When the user runs more than two profiles, or more than one machine, set up [hermes-fleet-compiler](https://github.com/grantjayy/hermes-fleet-compiler). Put the configuration from Phase 2 in its shared layer, in a private repository. From then on, change settings there, not in each profile. See [docs/fleet-and-soul.md](docs/fleet-and-soul.md).

## Phase 11 (optional): The Claude subscription through CLIProxyAPI

[CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI) holds the Claude login in one local service. Hermes, GBrain and other tools on the machine then share it through one local key, and a second Claude account can join later without a change in any of them. Oren runs this. One person with one account and only Hermes does not need it: the upstream plugin is simpler.

With CLIProxyAPI, use [hermes-claude-pooled](https://github.com/grantjayy/hermes-claude-pooled) in place of the upstream Claude subscription plugin, as its README says. Hermes' plugin scanner stops the install with a caution, because the plugin handles a login and starts processes. Tell the user, and add `--force` after their yes. Tell the user to read Anthropic's terms, which that README links, before they put a subscription behind a proxy.

## Phase 11b (optional): GBrain, a searchable library of the user's past

[GBrain](https://github.com/garrytan/gbrain) keeps notes, old AI chats, mail and decisions as pages that the agent can search and cite. Honcho knows who the user is; GBrain finds what happened. Install it as its [INSTALL_FOR_AGENTS.md](https://github.com/garrytan/gbrain/blob/stable/INSTALL_FOR_AGENTS.md) says. Never install `gbrain` from npm: that is another package. Then register it with `gbrain setup hermes`.

Check: `hermes mcp test gbrain` lists the tools, and in a new chat the agent finds a fact that you saved in an earlier one.

## Phase 12: Final check

Restart the gateway. Then check all of these in a new chat (on the messaging platform, or in the terminal for a terminal-only setup):

1. The agent answers, on the main model from Phase 2.
2. A destructive command is blocked by dcg: ask the agent to run `git reset --hard` in a scratch repository with an uncommitted change. The change is still there afterwards.
3. The memory receipt shows each section's `source_status` as `ready` or `empty`.
4. `skill_query` returns a relevant skill.
5. The tool list is short: ask the agent to list its tools. No `honcho_*`, `lcm_*` or `kanban_*` tool is in the list, and `tool_search` for "honcho search memory" finds the `honcho_*` tools.
6. `hermes plugins list` shows every plugin from this guide as enabled, in every profile (`hermes -p <profile> plugins list`).

Report each check to the user with its result, and list each place where the setup differs from Oren's (Phase 2b).
