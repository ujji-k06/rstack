---
name: rbx-reflect
description: Turns a session's mistakes and the user's corrections into rstack fixes (types, lint rules, specs, verify lines or skill text). Use when the user asks to reflect on a session, or names /rstack:rbx-reflect.
---

# rbx-reflect

Run at the end of a session, or straight after the user corrects you. Every lesson ends up as the strongest fix that would have caught it, so the next session can't repeat it. Prose is the last resort.

The rstack repo is `git -C "$(readlink -f <this skill's base directory>)" rev-parse --show-toplevel`. Its `template/` seeds new games, and its `plugin/` holds the skills and the reviewer agent.

1. **Collect.** Go back through this session and list, one line each:
   - every correction the user made
   - everything that needed more than two attempts
   - every check that failed late (the Stop hook, a reviewer critical item, Jest or a playtest in Studio)
   - every time Roblox, Studio, Rojo or the tooling behaved differently than a skill said it would

   Give each line what happened and what it cost. If there are none, say so and stop: an invented lesson is worse than none.
2. **Scope.** Decide where each lesson belongs:
   - **this game only:** the game's code, its lint config or its GAME.md Decisions
   - **every rstack game:** `template/`, or a skill or agent under `plugin/`
   - **this machine:** `~/.claude/hooks/memory.py add --global "[kind] text"` or `~/.claude/MCP-STACK.md`
3. **Pick the enforcer.** Take the first rung that would have caught it, and say why the rungs above it can't:
   1. a type, or a compile error (roblox-ts or TypeScript)
   2. a lint rule in `eslint.config.mjs`
   3. a spec case (only for invariants on the testing-policy list)
   4. a line in `.claude/verify`
   5. a step or gotcha in rbx-verify
   6. a step in a playbook, or a check in `agents/rbx-reviewer.md`
   7. a line in the rbx-stack canon (Traps when nothing else catches it)
   8. a memory note
4. **Check for overlap.** Grep the canon, playbooks, rbx-verify, the reviewer agent and the lint config for the topic. If a rule already covers it and was missed, sharpen or move that rule instead of adding a second one. The canon stays at 150 lines or fewer, so a new line there means merging or cutting another.
5. **Propose.** Show a numbered table: lesson, scope, enforcer, and the exact change (file plus a short diff). Then wait for the user to choose, unless they already said to apply everything.
6. **Apply and prove.** For each mechanical enforcer, plant the mistake, show the type, lint, spec or verify line failing on it, then remove the plant. For template changes, create a game with `rstack-new` in a scratch folder under `~/Projects/Roblox/` and run `.claude/verify` there; delete the folder afterwards.
7. **Commit** in the repo the change lives in, with the lesson in the message body. Template changes reach new games only. List the existing games (`ls -d ~/Projects/Roblox/*/GAME.md`) and offer to port the change to each.

**Reply:** the lessons found (or "none"); the table of changes, marking each applied or skipped; the proof for each mechanical enforcer (the failing output on the plant); the commits; the games still waiting for a port.
