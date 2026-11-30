---
name: rbx-verify
description: Proves a roblox-ts change in Roblox Studio through Studio MCP. Launch, Doctor, Evidence (Jest), Drive (playtest) and Cleanup.
disable-model-invocation: true
---

# rbx-verify

The main session runs this, one step at a time; subagents never call `mcp__studio__*`. Paths are relative to this skill's base directory. Every result you report is pasted output, not a summary of it.

## Launch

1. `mcp__studio__list_roblox_studios`. Studio takes 30 to 90 s to register after a place opens, so retry for up to 90 s. Keep the `id` for every later call.
2. Still `[]`: ask the user to open Studio on a Baseplate with Assistant's MCP server enabled, or open it yourself with the desktop MCP if you have it (this machine runs Studio under Vinegar; see `~/.claude/MCP-STACK.md`). If Studio stays closed, paste the `[]`, add `unverified: <check> (Studio closed)` to GAME.md, and don't claim the work is done.
3. In the game folder, start `npm run serve` in the background and leave it running. Studio's Rojo plugin offers Connect for `localhost:34872`: connect and accept the sync. Studio's sandbox can't read `~/Projects`, so code reaches it only through `rojo serve`.

## Doctor (once per session)

`execute_luau` with datamodel `Edit`; every line must say `yes`:
```lua
local RS, SSS = game:GetService("ReplicatedStorage"), game:GetService("ServerScriptService")
local nm = RS:FindFirstChild("rbxts_include") and RS.rbxts_include:FindFirstChild("node_modules")
return table.concat({
	"stamp " .. (RS:FindFirstChild("TS") and RS.TS:FindFirstChild("stamp") and "yes" or "no"),
	"jest " .. (nm and nm:FindFirstChild("@rbxts-js") and nm["@rbxts-js"]:FindFirstChild("Jest") and "yes" or "no"),
	"specs " .. (SSS:FindFirstChild("TS") and SSS.TS:FindFirstChild("jest.config") and "yes" or "no"),
}, "\n")
```
A `no` means Rojo is serving the wrong project or isn't connected: `npm run serve` serves `test.project.json`, which includes the specs and Jest.

## Evidence (Jest)

1. `npm run test:studio` compiles and writes a fresh build stamp. Wait about 3 s for Rojo to sync.
2. Read `run-jest.luau`, replace `__STAMP__` with the contents of `out/shared/stamp.txt`, and send it alone in one `execute_luau` call (datamodel `Edit`).
3. Paste the JSON. Only `"pass": true` passes; it needs a matching stamp, at least one test, and zero failed, pending, todo and errored suites. A stamp mismatch means Studio is running an older build: check that `npm run serve` is still running and rerun.
4. **Break-it check**, for each new spec case: break the behaviour it guards (flip the condition or stash the fix), run steps 1 to 3 and paste the red JSON naming that case, restore the code, run again and paste the green JSON. Commit once, after green.

## Drive (playtest)

1. `start_stop_play` with `is_start: true`, then `get_studio_state`; `Client` and `Server` datamodels should be listed.
2. Turn the device simulator off before clicking. With it on, `user_mouse_input` misses by the safe-area inset and still reports Success. Run on `Client`:
   `game:GetService("StudioDeviceSimulatorService"):StopSimulationAsync()`
3. Act like a player: `user_mouse_input` with `datamodel_type: "Client"` and `instance_path` such as `LocalPlayer.PlayerGui.HUD.Coins.Collect`, which you can find with `execute_luau` on `Client`.
4. **Positive assert:** read the visible effect after the server round trip (a label's `Text`, an instance that appeared) with `execute_luau` on `Client`, and paste the value. Firing a remote by hand only isolates a fault; it never counts as the pass. Remo names its RemoteEvents with dots (`currency.collect`), so look them up with `FindFirstChild`.
5. **Console gate:** `get_console_output`. Count the `Stack Begin` blocks whose script isn't `AssistantCommand` (your own `execute_luau` errors), plus the `Infinite yield` lines. Both counts must be 0. The output has no severity markers, so don't grep for "error". Known noise: `Roblox API services unavailable` (ProfileStore without API access) and `ContentId ... failed` from Baseplate assets.
6. **Devices:** for each of `samsung_galaxy_a06`, `ipad_10th_generation` and `xbox`, run `SetDeviceAsync(id)` on `Client`, wait 0.6 s, then `screen_capture`. Judge layout only: nothing clipped, overlapping or under a notch. Measure every tappable `AbsoluteSize`; on phones both sides must be at least 44.

## Cleanup

`SetDeviceAsync("iphone_17_pro")` (this Studio's usual device), then `start_stop_play` with `is_start: false`. Leave `npm run serve` running while work continues, and stop it at the end of the session.

## Gotchas

- In one `execute_luau` chunk, signal deliveries stop after a `require()` or `pcall()`. Split signal work across calls.
- `execute_luau` freezes Studio until it yields. Yield with `task.wait()` inside long loops.
- With `IgnoreGuiInset`, `AbsolutePosition` is measured from below the top bar, so a HUD near the top shows a negative Y. That is normal.
- Studio caches `require()` for the whole session. `run-jest.luau` runs Jest against a fresh copy of `jest.config` for that reason. Jest reloads the specs and the code under test on every run.
- Each spec file gets its own copy of roblox-ts's RuntimeLib. `src/server/jest.setup.ts` clears the previous copy's `_G` registrations, or the second file fails with "multiple TS runtimes".
