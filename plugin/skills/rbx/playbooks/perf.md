# Playbook: performance

For "it's laggy", a slow scene or system, or a health check before shipping. Read `../rbx-stack/references/performance.md` first: it holds the budgets, how to read the numbers, and the levers.

1. Write the symptom as a number and a place: which metric (frame time, draw calls, triangles, network, memory), on which view or action, and its budget. For a health check with no symptom, say so; the targets are every budget.
2. **Baseline.**
   1. Label suspect code with `debug.profilebegin("<feature>.<fn>")` and `debug.profileend()`, then `npm run test:studio`.
   2. Run rbx-verify Launch, then Drive steps 1 and 2: stamp check, Play, simulator off. Every run measures the same screen that way.
   3. Pick at least four `VIEWS`: spawn, the densest area, the busiest action, and the area the symptom names, if any. Find coordinates with `execute_luau`: the SpawnLocation, the character's HumanoidRootPart, or `GetBoundingBox()` of a model or tagged area. Look from where a player would stand.
   4. To measure an action, start it in an earlier `execute_luau` call and keep it running for the whole Measure call (about 15 s).
   5. Run rbx-verify Measure on `Client` with the views and `LABELS` three times, and paste the JSON results. The noise is each number's spread (largest minus smallest). A longer `SECONDS` won't shrink it, because the profiler keeps at most 256 frames.
3. **Compare** each number with its budget, in a table in your reply. If everything is under budget and there is no symptom, stop: record the baseline under Decisions in GAME.md and change nothing. Don't optimise what you haven't measured.
4. **Locate** the cause before changing anything. If several things are over budget, take them in this order: per-frame CPU that runs in every view (phones are several times slower than this PC), then the worst view over budget, then network scaled to a full server, then memory.
   - **Render:** find the worst view. Parent one tagged group or folder to nil on the client, re-measure that view, and restore it. Repeat until one group accounts for the cost.
   - **CPU:** split the hot job into labels until one scope holds most of the time.
   - **Network:** compare `recvKBps` with the feature running and with its wiring commented out, or count store sync messages: on `Client`, connect to `ReplicatedStorage.ZAP.ZAP_RELIABLE.OnClientEvent` in one `execute_luau` call and add up `#inst`, its second argument, then read the total from a later call. Each `inst` entry is one dispatch or hydrate, because no other template event carries `unknown` or an Instance. Count the moving physics assemblies too, then scale to a full server.
   - **Memory:** Studio can't measure it. Write `unverified: client memory (needs a device: F9)` in GAME.md, and ask the user for the number if memory is the symptom.
5. **Change one thing:** the smallest lever from the reference that matches the cause. If the lever moves work to the client (client-side visuals, culling, local movement), the server must still decide every outcome.
6. **Re-measure** with the same views, labels and duration, three times. Paste a before-and-after table. Keep the change only if the target metric moved by more than the noise and nothing else got worse; otherwise revert it and go back to step 4. In Studio, client and server share a process, so a faster client also runs more server frames: traffic the server sends every frame rises with it, and that is not a regression.
7. **Prove nothing broke:** every line of `.claude/verify`, rbx-verify Evidence, and rbx-verify Drive on the affected feature. If the feature has no UI, assert its effect instead: call its public API from `execute_luau`, or read what it changes. Send any change that moves work to the client to the `rstack:rbx-reviewer` agent.
8. Keep labels on code that runs every frame, since they cost little and speed up the next measurement; remove the rest. Record the change under Decisions in GAME.md as date, metric before and after, and lever. Write every problem you measured but didn't fix under Gaps, with its number and the lever you would use. Commit with the numbers in the message body.

**Reply:** the symptom as a number; the budget table, before and after; the cause, with the measurement that located it; the change; the numbers after it, with the noise range; the checks that passed; the problems left under Gaps; any lines under Unverified, such as memory and on-device frame time.
