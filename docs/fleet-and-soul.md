# The fleet compiler and the SOUL template

## Why a compiler

With one profile on one machine, you edit `~/.hermes/config.yaml` and `SOUL.md` by hand. With several profiles on several machines, hand edits drift: one profile gets a fix, another does not, and nobody knows which value is live where.

[hermes-fleet-compiler](https://github.com/grantjayy/hermes-fleet-compiler) keeps one private repository as the single source. It builds every profile's `config.yaml` and `SOUL.md` from layered YAML files:

1. Shared defaults for every machine.
2. Optional layers that some machines opt into (for example settings for every Mac).
3. One file per machine.
4. One file per profile.

A later layer overrides an earlier one, key by key. `fleet explain <key>` shows which file set a value. The build refuses to overwrite a file that someone edited by hand, so a live edit is never lost silently.

Keep secrets out of the repository. The compiler reads them from each machine's `.env` files or from a secret store.

Oren Stack publishes the compiler, not its configuration. Your configuration lives in your own private repository.

## How to start

1. Create a private repository from the compiler's `examples/` folder.
2. Move your current settings into `shared/config.yaml`. Keep only the values that differ per machine or per profile in their own files.
3. Run `fleet check`, then `fleet build`, on each machine.
4. From then on, change settings in the repository and rebuild. Do not edit the live files.

## The SOUL template

A SOUL is the agent's standing instructions. Oren's SOUL makes the agent an operator: it owns the outcome, researches before it plans, asks only for real decisions, separates actions by risk, and writes short, plain messages.

[templates/SOUL.md](../templates/SOUL.md) is that SOUL with the personal parts removed. Its sections:

- **Role:** who the agent works for and what it may not hand back.
- **Harness usage:** errors, skills, hidden tools, past work, memory, plans, waiting, cleanup.
- **Delegation:** subagents, workers, and second opinions.
- **Simplicity** and **Root constraint:** how to choose a design and how to find a cause.
- **Bounded work:** plan, direction checks, execution, stops and completion.
- **Action tiers:** what to do freely, what to do because it can be undone, and what to ask about first.
- **Communication style:** sentence rules, the `Decisions` section, and markers.

With the compiler, split the template into one fragment file per section. A list in `souls/souls.yaml` names the fragments for each machine or profile, in order. Profiles that need an extra rule (for example a profile that also serves a shared Slack workspace) add one fragment. Every other profile keeps the same SOUL.
