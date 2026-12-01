# Playbook: finalize a system

Takes a feature that already works and makes it production quality. Publishing the game is a separate job.

1. Name the system and list every file it owns in all three realms, plus its events in `net.zap`, save fields and spec. In one line, state what "final" means for it: the player-visible behaviour and the server rules.
2. Walk `../rbx-stack/references/production.md` for this system only. Write a table in your reply: each item that applies, marked done (with the file and line), gap, or n/a (with the reason).
3. Close the gaps, in this order:
   1. Data loss: save schema check, a version field with a migration for any changed field, flush before any save that matters, cleanup on leave.
   2. Cheating: intent-only `SingleSync` client events with bounded Zap types, handlers that drop repeats, and server rechecks of every rule.
   3. Leaks: a privacy filter if the slice holds per-player data other players must not see.
   4. Money: ProcessReceipt idempotency by `PurchaseId`, and PolicyService for paid random items.
   5. Player experience: loading, error and press feedback, gamepad selection, reduced motion, filtered player text.
   6. Live ops: analytics events for each economy source, sink and funnel step, and tuning values moved to Experience Configs through an injected dependency with code defaults.
   7. Streaming: client code finds world parts by tag and copes with parts that aren't there.
4. Give each invariant you added a spec case if it is on the testing-policy list (migrations, privacy filter, idempotency), with the break-it check for every new case.
5. If the system runs every frame, or on rapid player input: label its hot code with `debug.profilebegin`, run rbx-verify Measure, and compare the numbers with the budgets in `../rbx-stack/references/performance.md`. For network, compare `recvKBps` with the system running and with its wiring commented out, then scale to a full server. If anything is over budget, add `perf.md`'s steps to the todo list here and work them before continuing. Record the numbers under Decisions.
6. Run every line of `.claude/verify` (it is a list of commands, not a script), then send the whole system (not only the last diff) to the `rstack:rbx-reviewer` agent and fix its critical items.
7. Run rbx-verify Evidence and Drive on all four devices, including every UI state you added (loading, error, empty).
8. Update GAME.md: mark the feature final, delete the Gaps lines this pass resolved, and write anything still unproven under Unverified (for example, saving across a rejoin, which only a published place can show). Commit.

**Reply:** the system and its files; the checklist table, with counts of done, closed, n/a and left; the specs added, each with its red and green JSON verdict lines; the reviewer's verdict; the playtest asserts and device sizes; the lines left under Unverified.
