---
name: rbx
description: Runs rstack playbooks (new game, feature, bug fix) for roblox-ts games.
disable-model-invocation: true
argument-hint: "[new-game | feature | bug-fix | finalize | ui | perf] <what>"
---

# rbx

Every path in this skill and its playbooks is relative to this skill's base directory, shown above. Resolve them to absolute paths before you hand them to a subagent.

## Every run

1. **Restate.** Open your first reply with the goal in one line and the smallest change that meets it.
2. **Clear the debt.** Read `GAME.md` if the game exists yet. Each line under "Unverified" is a check that never ran in Studio. Run it through rbx-verify and delete the line once it passes. If Studio is unavailable, say so and keep the line. A line that says it needs a device or a published place stays until the user reports the result.
3. **Pick a playbook** from `$ARGUMENTS` or the request:
   - `playbooks/new-game.md`: a new game, or a fresh `rstack-new` project whose GAME.md still has the placeholder pitch.
   - `playbooks/feature.md`: anything a player will see or the server will enforce.
   - `playbooks/bug-fix.md`: something that worked, or should have, and doesn't.
   - `playbooks/finalize.md`: a feature that works and should now be production quality (finish, harden, polish, make it ready).
   - `playbooks/ui.md`: a new screen, menu, HUD element or modal, or how existing UI looks, fits or navigates.
   - `playbooks/perf.md`: lag, low frame rate, too many draw calls, heavy network or memory, or a performance health check.
   - None fits (a question, a rename, a config tweak): answer or do it directly under the canon, then verify as rbx-verify says.
4. **Copy the playbook's steps into the todo list word for word** (into your first reply, numbered, if you have no todo tool) and work them in order. Don't merge or skip steps; if one doesn't apply, mark it done with the reason.
5. **Read before you write.** Load the `rbx-stack` skill (or read `../rbx-stack/SKILL.md`) before touching code, and read `../rbx-verify/SKILL.md` before the first check in Studio. Read `principles.md` once per session.
6. **End with the playbook's Reply spec**, and name each principle that shaped a decision.

## Machine-local parts

`rstack-new` on PATH and the Stop hook that runs `.claude/verify` live outside this plugin, in `~/.local/bin` and `~/.claude`. If the Stop hook is missing, run every line of `.claude/verify` yourself before you call work done.

## Delegation

- Studio is a single shared instance. Only the main session calls `mcp__studio__*`, one step at a time.
- Delegate mechanical file work across about 10 or more files, or recon you don't need to read yourself. A change you have to plan from the code (a feature, a screen) is cheaper done in the main session. A kickoff for a subagent that edits files starts with: `Read <absolute path to worker.md> before anything else.` Then name the files, the data shape and the checks. Read-only recon goes to `scout` without it.
- You own the result. Read the subagent's diff yourself before you verify or commit it.
- A non-trivial diff goes to the `rstack:rbx-reviewer` agent before Studio verification (the playbooks say where). It reads the canon and the production checklist itself. Fix its critical items before committing, and paste its report verbatim.
