# Oren Stack setup (instructions for an agent)

You are an agent that sets up Oren Stack for your user. Follow the phases in order. Each phase ends with a check. Do not go to the next phase until the check passes.

The result is a general-purpose Hermes Agent: not only for coding. It runs on a messaging platform (Discord or Slack) or in the terminal, with one profile for each area of the user's life.

## Rules for you

- Ask the user before any step that needs a key, an account, money, or a gateway restart. Batch your questions: ask for all keys of a phase at once.
- Put secrets only in the profile's `.env` file (or with `hermes config set`, which routes secrets there). Never put a secret in `config.yaml`, in a repository, or in a chat message.
- Make each configuration change with `hermes config set <key> <value>` or by editing `~/.hermes/config.yaml`. After a change, read the value back with `hermes config get <key>`. For plugin keys (`lcm.*`, `hermes-honcho-memory.*`), `hermes config set` warns that the key is not recognized. The warning is expected: add `--force`.
- Your shell has no terminal (TTY), so use the non-interactive commands below. `hermes setup` and bare `hermes plugins` need a terminal; use `hermes config set` and `hermes plugins list`.
- Hermes loads plugins when the gateway starts. After a phase installs a plugin, restart the gateway before you run the check (see "Restart the gateway" below). Ask the user once, at the start, whether you may restart it during setup.
- When a check fails, read the log (`~/.hermes/logs/`) and fix the cause. Do not skip the check.
- Each phase names the default settings. They come from [docs/defaults.md](docs/defaults.md), which lists what Oren runs today. Use them unless the user wants something else.
- Optional phases are marked. Ask the user whether they want each one.

### Restart the gateway

- With a service manager (systemd on Linux, launchd on macOS): `hermes gateway restart`. It returns when the new gateway runs.
- Without one (for example in a container): `hermes gateway restart` runs the new gateway in the foreground and does not return. Start it in the background: `nohup hermes gateway restart > ~/.hermes/logs/gateway-restart.log 2>&1 &`. Then check `hermes gateway status`.

## Phase 0: Decide the layout with the user

Ask the user:

1. Which messaging platform: Discord, Slack, or the terminal only?
2. Which areas of life get their own profile? Suggest one profile per area where the work rarely overlaps, for example `default` (personal), `work`, and `projects`. Each profile gets separate memory, so recalled memory stays on topic. Keep the number small. See [docs/profiles-and-machines.md](docs/profiles-and-machines.md).
3. Which model providers they have: API keys, a Claude or ChatGPT subscription, or both.
4. Whether they want to self-host the memory server (recommended, needs Docker) or use Honcho cloud.

Check: you have written answers to all four questions.

## Phase 1: Install Hermes Agent Oren

Hermes Agent Oren is upstream Hermes Agent plus a small set of fixes and hooks that the plugins below use. Install it with the upstream installer, pointed at the fork:

```bash
curl -fsSL https://raw.githubusercontent.com/grantjayy/hermes-agent-oren/main/scripts/install.sh \
  | HERMES_REPO_URL=https://github.com/grantjayy/hermes-agent-oren.git bash -s -- --channel main
```

On a Linux server without a desktop, add `--skip-computer-use` after `--channel main`. If Hermes Agent is already installed from upstream, ask the user before you replace it.

Set the main model. Oren uses a strong model at `medium` reasoning for every turn (see [docs/defaults.md](docs/defaults.md)). For example, with an OpenRouter key:

```bash
hermes config set OPENROUTER_API_KEY <key>
hermes config set model.provider openrouter
hermes config set model.default anthropic/claude-sonnet-4.5
hermes config set agent.reasoning_effort medium --force
```

A user at a terminal can run `hermes setup` instead.

On a host with systemd or launchd, install the gateway service: `hermes gateway install`. The installer skips this step when it has no terminal. Set up the messaging platform (Discord or Slack) as the Hermes documentation says.

Check: `hermes --version` prints a version, and a one-shot chat answers: `hermes chat -q 'Reply with exactly: OK' --oneshot`.

## Phase 2: Shell safety and short output

Install [dcg](https://github.com/Dicklesworthstone/destructive_command_guard) with the verified install recipe in its README, then run `dcg_install --easy-mode`. On Linux, install its tools first: `sudo apt-get install -y minisign python3-yaml`. Without PyYAML the installer cannot add the Hermes hook.

The installer adds a `pre_tool_call` shell hook to `~/.hermes/config.yaml`. It rewrites the file without its comments and keeps a `.bak` copy. Make sure that the hook looks like this, with an absolute path and `timeout: 10`. The installer writes `timeout: 30`, so edit that line:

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

Restart the gateway.

Check: `dcg explain "git reset --hard"` reports a block. `hermes plugins list` shows `rtk-rewrite` as enabled. In a chat, ask the agent to run `git status` in any repository: the tool line shows `rtk git status`.

## Phase 3: Long sessions with LCM

Install [hermes-lcm](https://github.com/stephenschoettler/hermes-lcm) as its README says (`git clone` into `~/.hermes/plugins/hermes-lcm`, then its `scripts/install.sh`), then `hermes plugins enable hermes-lcm`. Set:

```yaml
context:
  engine: lcm
lcm:
  context_threshold: 0.88
  summary_reasoning_effort: medium
  expansion_reasoning_effort: medium
compression:
  max_attempts: 10
  context_timeout_seconds: 900
```

Oren sets `context_threshold: 0.8823529412` so that LCM compacts at 400,000 tokens of its 450,000-token window; `0.88` is a good value for any window. LCM writes its summaries with the auxiliary `compression` model. Use a fast model with a large context window. Oren uses Grok 4.6 through a subscription (see [docs/defaults.md](docs/defaults.md)). Pay-as-you-go example:

```bash
hermes config set auxiliary.compression.provider openrouter
hermes config set auxiliary.compression.model x-ai/grok-4.6
hermes config set auxiliary.compression.reasoning_effort medium
```

Restart the gateway.

Check: `hermes config get context.engine` prints `lcm`, `~/.hermes/logs/agent.log` has `registered context engine: lcm`, and the agent can call `lcm_status`.

## Phase 4: Memory

### 4a. The memory server

Recommended: self-host [Honcho Oren](https://github.com/grantjayy/honcho-oren) with Docker Compose, as its README says. Its example configuration carries the models and reasoning levels that Oren runs. It needs two keys: `OPENROUTER_API_KEY` and `VOYAGE_API_KEY`. Ask the user for them.

Alternative: Honcho cloud (`https://api.honcho.dev`) with a `HONCHO_API_KEY`. Read [docs/memory-cost.md](docs/memory-cost.md) first.

Check: the server answers on its URL (for a local server, `curl http://127.0.0.1:8000/health` returns `{"status":"ok"}`).

### 4b. The memory plugin

```bash
hermes plugins install grantjayy/hermes-honcho-memory --enable --yes-deps
```

Then set the settings below (`hermes config set ... --force`) and follow its README:

```yaml
memory:
  provider: hermes-honcho-memory
  memory_char_limit: 8000
hermes-honcho-memory:
  base_url: http://localhost:8000
  workspace_id: hermes
  timeout: 8
  reasoning_level: low
```

Put `HONCHO_API_KEY` in the profile's `.env`. The plugin needs a value: without one it warns and Hermes keeps its built-in memory. With Honcho Oren's default (auth off, listening on `127.0.0.1`), any value works, for example `local`. If the user turns auth on, make a token as the Honcho Oren README says. For Honcho cloud, use the cloud key and set `base_url: https://api.honcho.dev`.

### 4c. The shared search query

```bash
hermes plugins install grantjayy/hermes-query-expansion --enable --yes-deps
```

It uses the auxiliary route `memory_query_rewrite`. The default is a small fast model on Cerebras. Ask the user for `CEREBRAS_API_KEY`, or point the route at another fast model.

Restart the gateway.

Check: start a new chat and send two real questions. Then ask the agent to quote the "Memory completeness" receipt from its context. Each section's `source_status` is `ready` or `empty`. On a new install the first turn can show `peer` as `failed`, because the memory server has no record of the user yet; from the second turn it reads `empty` or `ready`. The top-level `status` reads `partial` when a section was trimmed to fit, which is normal.

## Phase 5: The skill resolver

```bash
hermes plugins install grantjayy/hermes-skill-resolver --enable --yes-deps
```

Its defaults are the settings that Oren runs, so it needs no configuration. It needs `VOYAGE_AI_API_KEY` in the profile's `.env` for embeddings and rerank. `TYPESAFE_AI_JEV_KEY` adds a relevance check. Without a key it falls back to a simpler mode and logs a warning. Follow its README for the rest.

Restart the gateway.

Check: in a chat, ask the agent to call `skill_query` with a task that one of the installed skills covers. The answer names that skill.

## Phase 6: A short tool list

Tool search keeps rarely used tools out of each request. Oren defers its memory, LCM, Kanban, browser vault and media tools, and lists only a few groups by name. `hermes config set` accepts a JSON list for each list below.

```yaml
tools:
  tool_search:
    listing_max_tokens: 1000
    defer:
      - session_search
      - image_generate
      - text_to_speech
      - vision_analyze
      - skill_manage
      - skills_list
      - delegate_task
      - honcho_conclude
      - honcho_reasoning
      - honcho_search
      - honcho_profile
      - honcho_context
      - lcm_expand
      - lcm_expand_query
      - lcm_grep
      - lcm_describe
    listing_groups:
      - lcm
      - hermes-honcho-memory
      - session_search
      - memory
      - skills
```

Add other tools that the user rarely needs. The full list that Oren uses is in [docs/defaults.md](docs/defaults.md).

Check: start a new chat and ask the agent to list its tools. The deferred tools are not in the list, and `tool_search` finds them.

## Phase 7: The SOUL

Copy [templates/SOUL.md](templates/SOUL.md) to `~/.hermes/SOUL.md`. Fill in the placeholders with the user: their name, what the agent may do without asking, and how they want messages written. Remove the comment at the top. Keep the rest.

Check: ask the agent "What may you do without asking me?" It answers from the SOUL.

## Phase 8 (optional): More plugins

Ask the user which of these they want:

- `grantjayy/hermes-model-shortcut`: start a thread on another model with `!m <alias> <prompt>`.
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

When the user runs more than two profiles, or more than one machine, set up [hermes-fleet-compiler](https://github.com/grantjayy/hermes-fleet-compiler). Move the settings from Phases 2 to 9 into its layered files in a private repository. From then on, change settings there, not in each profile. See [docs/fleet-and-soul.md](docs/fleet-and-soul.md).

## Phase 11 (optional): Claude subscriptions at high volume

Skip this phase unless the user runs [CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI) in front of a pool of Claude subscription accounts and sends high volume. Then use [hermes-claude-pooled](https://github.com/grantjayy/hermes-claude-pooled) in place of the upstream Claude subscription plugin, as its README says. Everyone else uses the upstream plugin.

## Phase 12: Final check

Restart the gateway. Then check all of these in a new chat (on the messaging platform, or in the terminal for a terminal-only setup):

1. The agent answers.
2. A destructive command is blocked by dcg: ask the agent to run `git reset --hard` in a scratch repository with an uncommitted change. The change is still there afterwards.
3. The memory receipt shows each section's `source_status` as `ready` or `empty`.
4. `skill_query` returns a relevant skill.
5. `hermes plugins list` shows every plugin from this guide as enabled, in every profile (`hermes -p <profile> plugins list`).

Report each check to the user with its result.
