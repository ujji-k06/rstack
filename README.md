# rstack

rstack is for making Roblox games in TypeScript with [Claude Code](https://code.claude.com/docs/en/overview). It has a game template, a command that starts a new game from it, and a Claude Code plugin with playbooks and checks for working on that game.

- `template/` is a small working game on [roblox-ts](https://roblox-ts.com). It uses Reflex for state, React for the UI, Zap for networking, ProfileStore for saves and Jest for tests. Its one feature, a button that collects coins, shows how they fit together.
- `bin/rstack-new` copies the template into a new folder, installs its packages, runs its checks and makes the first commit.
- `bin/studio-up` opens a place in Roblox Studio on Linux, through [Vinegar](https://vinegarhq.org) and Hyprland.
- `plugin/` is the Claude Code plugin.
- `cloud/` sets up Claude Code cloud sessions for rstack games. [Its README](cloud/README.md) has the steps.

## Install

You need Bash, Git, Node 24 or later and [Rokit](https://github.com/rojo-rbx/rokit), with [Rojo](https://rojo.space) 7.8.1 and [rojo-doctor](https://github.com/ujji-k06/rojo-doctor) on your PATH.

```sh
git clone https://github.com/ujji-k06/rstack
ln -s "$PWD"/rstack/bin/* ~/.local/bin/
claude plugin marketplace add ujji-k06/rstack
claude plugin install rstack@rstack
```

To check work in Studio, the plugin needs [Roblox's Studio MCP server](https://create.roblox.com/docs/studio/mcp), added to Claude Code under the name `studio`. Modelling needs Blender 5.3, Lune, resvg, and Python 3.14 with numpy and Pillow.

## Make a game

```sh
rstack-new my-game
cd my-game
npm run serve
```

Connect the Rojo plugin in Studio. Then run `claude` in the same folder and describe your game after `/rstack:rbx new-game`.

## Skills

| Skill | What it does |
|---|---|
| `/rstack:rbx` | Works through a playbook for a new game, a feature, a bug fix, finalising a feature, UI, visual effects, sound, animation, performance or publishing |
| `/rstack:rbx-stack` | Holds the conventions for game code |
| `/rstack:rbx-verify` | Checks a change in Studio with Jest, playtests, UI audits and performance measurements |
| `/rstack:rbx-model` | Models a prop, vehicle or building in Blender and packs it for Studio |
| `/rstack:rbx-map` | Builds a map, or adds detail to one that exists, so that every part looks like the same place |
| `/rstack:rbx-status` | Reports where a game stands, from its files and git |
| `/rstack:rbx-reflect` | Turns a session's mistakes into fixes to rstack |

The plugin also has `rbx-reviewer`, an agent that reviews a change without editing it.

## Licence

rstack has no licence, so ask before you reuse it. The ProfileStore in `template/src/server/profile-store` is MAD STUDIO's, under the Apache License 2.0, and its licence is beside it.
