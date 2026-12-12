# Profiles, gateways and machines

## One agent, several profiles

Oren is one agent. Every profile has the same SOUL and the same settings. The only difference between profiles is the name, and the name is the memory lane in Honcho.

Make one profile for each area of life where the work rarely overlaps. Oren has four: personal life, company operations, marketing, and side projects.

Why profiles and not separate specialist agents:

- **Memory stays on topic.** A profile recalls only its own lane, so the memory block for a marketing thread holds marketing facts.
- **Threads know about each other.** Inside a profile, each turn sees recent activity from the other threads of the same profile. You do not have to repeat what is going on next door.
- **Skills do the specializing.** One agent with hundreds of skills and a good resolver handles IT, writing, research and planning. It needs the right procedure for each task, not a different agent.
- **Cost stays low.** Each profile is one memory lane and one set of background work.

Use a separate agent only when the work needs hard walls: different permissions, other people who talk to it, or data that must not mix. Oren's company team bots run that way, on their own server.

## Routing channels to profiles

One gateway can serve several profiles. Turn on `gateway.multiplex_profiles` and bind each channel to its profile with `gateway.profile_routes`. A thread inherits its parent channel's route.

```yaml
gateway:
  multiplex_profiles: true
  profile_routes:
    - name: work
      platform: discord
      chat_id: "<work channel id>"
      profile: work
    - name: projects
      platform: discord
      chat_id: "<projects channel id>"
      profile: projects
```

Messages in other channels go to the `default` profile.

## Several gateways on several machines

When the work grows, one gateway's event loop gets slow. Oren Stack then runs one gateway per machine, each with its own name and its own chat bot. You talk to a gateway by name and profile ("the ops profile on the second machine").

Give each machine a role that fits its hardware:

- A Mac for work that needs macOS (iMessage, Apple apps, Apple silicon builds).
- The strongest Linux machine for heavy work: model proxies, the memory server, databases, many parallel workers.
- A small, cheap machine that only watches the others and alerts when one goes down.

Every machine runs the same configuration, built by [hermes-fleet-compiler](https://github.com/grantjayy/hermes-fleet-compiler). See [fleet-and-soul.md](fleet-and-soul.md).
