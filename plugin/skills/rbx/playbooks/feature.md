# Playbook: feature

1. Write the feature as player-visible behaviour plus the server rule that enforces it, in two lines.
2. Name the data shape before any code, in your reply: state fields and their types, actions, selectors, intent events for `net.zap` with bounded types, and new save fields. Keep state terse; derive the rest with selectors.
3. Find the closest existing feature (the `currency` reference at least) and copy its file layout:
   - `src/shared/features/<name>/index.ts`: slice, actions, selectors
   - `src/server/features/<name>/index.ts`: `create<Name>(deps)` with every source of variation injected
   - `src/client/features/<name>/index.tsx`: components and hooks. If the feature adds a menu or a new screen, add `ui.md` steps 2 to 4 to the todo list for that part, and at step 9 run `ui.md` steps 6 to 8 in place of the device screenshots.
   - edits to `src/shared/store/index.ts`, `src/shared/save.ts`, `net.zap` (then run `zap`) and `selectPlayerSave` in `src/server/data/index.ts` as the shape requires
4. Wire it in `main.server.ts`, `main.client.tsx` and `app.tsx` (to mount it), and nowhere else.
5. Decide whether the feature needs a spec. Only the invariants listed in CLAUDE.md's testing policy qualify. If it does: one `<name>.spec.ts` next to the server feature, 3 to 8 cases against the public API, then the break-it check for every case (rbx-verify Evidence).
6. Run every line of `.claude/verify` (it is a list of commands, not a script) until each passes.
7. Send a non-trivial diff to the `rstack:rbx-reviewer` agent and fix its critical items now, before Studio. Write its other findings into GAME.md under Gaps or Unverified.
8. rbx-verify Evidence: paste the stamp-matched JSON with `pass: true`.
9. rbx-verify Drive: trigger the feature the way a player would, assert its visible effect after the server round trip, pass the console gate, and screenshot it on the four rbx-verify devices.
10. Update the feature's line in GAME.md, then commit.

**Reply:** the two-line behaviour; the data shape as built; files changed; the Jest JSON verdict line (or why the feature has no spec); the playtest assert with its observed value; device sizes checked and the smallest touch target measured; anything written under Unverified or Gaps.
