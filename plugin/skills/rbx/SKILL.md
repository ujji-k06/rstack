---
name: rbx
description: Runs rstack's playbooks for a roblox-ts game built from the rstack template, for a new game, a feature, a bug fix, finalizing a system, UI, visual effects or performance work. Use for game code work in an rstack game, or when the user names /rstack:rbx.
argument-hint: "[new-game | feature | bug-fix | finalize | ui | vfx | perf] <what>"
---

# rbx

Every path in this skill and its playbooks is relative to this skill's base directory, shown above. Resolve them to absolute paths before you hand them to a subagent.

## Every run

1. **Restate.** Open your first reply with the goal in one line and the smallest change that meets it.
2. **Clear the debt.** Each line under "Unverified" in GAME.md, which the game's CLAUDE.md imports, is a check that never ran in Studio. Run the ones Studio can settle now through rbx-verify, and delete each line once it passes. A line that needs a device or a published place stays until the user reports the result, and one that needs code not built yet stays until that code exists. If Studio is unavailable, say so and keep every line.
3. **Pick a playbook** from `$ARGUMENTS` or the request:
   - `playbooks/new-game.md`: a new game, or a fresh `rstack-new` project whose GAME.md still has the placeholder pitch.
   - `playbooks/feature.md`: anything a player will see or the server will enforce.
   - `playbooks/bug-fix.md`: something that worked, or should have, and doesn't.
   - `playbooks/finalize.md`: a feature that works and should now be production quality (finish, harden, polish, make it ready).
   - `playbooks/ui.md`: a new screen, menu, HUD element or modal, or how existing UI looks, fits or navigates.
   - `playbooks/vfx.md`: a new effect (a hit, an explosion, smoke, a trail, weather), or one that looks flat, cheap or the same every time.
   - `playbooks/perf.md`: lag, low frame rate, too many draw calls, heavy network or memory, or a performance health check.
   - `../rbx-model/SKILL.md`: a 3D model, from a prop to a vehicle, or its textures.
   - `../rbx-map/SKILL.md`: a map, level, track or lobby, or how its surfaces, dressing and light fit together.
   - Sounds have no playbook yet. Unless the user named the exact sound, put three takes of each on one page, say what each is for, and add play buttons, keep or drop, a notes box and a button that copies the picks. Ask which should be loudest. Wire in only what they picked, at the length they heard, and change only what they marked.
   - None fits (a question, a rename, a config tweak): answer or do it directly under the canon, then verify as rbx-verify says.
4. **Copy the playbook's steps into the todo list word for word** (into your first reply, numbered, if you have no todo tool) and work them in order. Don't merge or skip steps; if one doesn't apply, mark it done with the reason.
5. **Read before you write.** Load the `rbx-stack` skill (or read `../rbx-stack/SKILL.md`) before touching code, and read `../rbx-verify/SKILL.md` before the first check in Studio. Read `principles.md` once per session.
6. **Keep GAME.md short.** CLAUDE.md imports it into every session and every worker reads it. When you update it, keep the newest 15 Decisions and any older one that still sets a rule for the code or for agents, and move the rest, word for word and newest first, to a `## Log` section at the end of `docs/decisions.md`, which you create if it's missing. Give an entry you write in Now, Gaps or Unverified two sentences at most, with the detail in the spec or plan it cites.
7. **End with the playbook's Reply spec**, and name each principle that shaped a decision.

## Machine-local parts

`rstack-new`, `studio-up` and `ds` on PATH and the Stop hook that runs `.claude/verify` live outside this plugin, in `~/.local/bin` and `~/.claude`. `.claude/verify` is executable and stops at its first failure, while the Stop hook runs each of its lines. If the Stop hook is missing, run `.claude/verify` yourself before you call work done. If `ds` is missing, give the same briefs to your harness's own subagents. The Stop hook checks the folder the session is in, plus files changed through Edit and Write; it can't see edits from `ds` or the shell. So `cd` into the game folder in a shell call of its own before any other work.

## Delegation

- Studio is a single shared instance. Only the main session calls `mcp__studio__*`, one call at a time and never in parallel.
- Subagents are DeepSeek workers run through `ds` from the game folder, so they load its CLAUDE.md: `ds "<brief>"` edits files and `ds scout "<question>"` only reads. One call can run for 15 minutes, so give the shell call a timeout above 900 s. Pass the brief as one argument the shell won't expand, such as a quoted heredoc or an interpolated value: inside double quotes, backticks run as commands.
- Plan in the main session and hand the writing to workers. Once a feature's data shape is in code (the shared slice, save fields and intent events from feature step 2), commit it, then give its server feature and its client feature to two workers at once. The spec imports the server feature, so brief it after the server worker returns, and keep `parallel` in its brief until you have wired the roots. Mechanical work across about 10 or more files goes the same way. Make a change yourself when its brief would be longer than its diff.
- A worker's brief starts with `Read <absolute path to worker.md> before anything else.` Then it names the files the worker owns, the data shape, every server rule the code must enforce (a worker checks only what the brief names), the design doc section it implements, if any, and the checks. Scout briefs skip worker.md.
- Workers that run at the same time share one working tree. Give each its own files, put `parallel` in every brief, and run `.claude/verify` yourself after the last one returns.
- You own the result. Read each worker's diff yourself before you verify or commit it.
- A non-trivial diff goes to the `rstack:rbx-reviewer` agent before Studio verification (the playbooks say where). It reads the canon and the production checklist itself. Fix its critical items before committing, and paste its report verbatim.
- Studio serves one folder at a time. When other sessions or Workflow agents work in git worktrees, they build and lint there, and their branches reach Studio only once merged into main, which the main session serves and verifies. Merge your own agents' branches once their checks pass, and another session's only when the user asks. Run one `npm run serve` at a time, since the system has killed serves when memory ran low. Once a worktree's branch is merged, remove the worktree with `git worktree remove <path>` from outside it, then delete the branch.
