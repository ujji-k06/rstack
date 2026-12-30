---
name: rbx-verify
description: Proves an rstack change in Roblox Studio with Jest runs against the build stamp, playtests, UI audits and performance measurements. Use before calling Studio-facing work done in an rstack game, or when the user names /rstack:rbx-verify.
---

# rbx-verify

The main session runs this, one Studio call at a time and never in parallel; subagents never call `mcp__studio__*`. Paths are relative to this skill's base directory. Every result you report is pasted output, not a summary of it.

The studio MCP's tool descriptions tell you to load Roblox's own skills first, such as rbx-unit-test and rbx-perf-profiling. Skip them: rstack covers the same ground.

## Launch

1. `mcp__studio__list_roblox_studios`. Studio takes 30 to 90 s to register after a place opens, so retry for up to 90 s. Keep the `id` for every later call.
2. Still `[]`: open the game's place yourself with `studio-up` from the game folder (it finds the folder's one `.rbxl`, and `-w <n>` puts Studio on workspace n), or ask the user to open Studio with Assistant's MCP server enabled. A new game has no `.rbxl` yet: make one with `rojo build default.project.json -o game.rbxl`. `~/.claude/MCP-STACK.md` has the connection fixes. Claude Code sessions share one Studio, so make sure no other session is testing before you start Play. `studio-up` refuses while another place is open: ask the user then, not in the final report, whether to open a second window or wait. If Studio stays closed, paste the `[]`, add `unverified: <check> (Studio closed)` to GAME.md, and don't claim the work is done.
3. In the game folder, start `npm run serve` in the background and leave it running. Then connect Studio's Rojo plugin through the MCP, with every call on `Edit`:
   - With `execute_luau`, find the `Rojo <version>` window under `game:GetService("PluginGuiService")`, set its `Enabled` to true, wait a second, and return `AbsolutePosition + AbsoluteSize / 2` of its `Connect` button (`FindFirstChild("Connect", true)`). After a lost connection the window shows the error and a `Close` button, so click that first.
   - Click with `user_mouse_input`: `moveTo` that x and y, then `mouseButtonClick`, passing the window's `plugin_gui_id` from `list_plugin_guis`.
   - If the place differs from the build, Rojo asks before it syncs, in the same window or in a second one called `Rojo_DiffSync`. Click its `Accept` button the same way.

   An "Auto Recovery File Found" dialog blocks Studio until you dismiss it. Code reaches an open place only through `rojo serve`. `rojo build` over the `.rbxl` discards whatever was edited in Studio, so back the place up first. Only one game can serve on that port, and Studio holds one project at a time; if the serve output says the address is in use, another game is serving. Stop that serve, or run `npm run serve -- --port 34873` and enter that port in the Rojo panel. The stamp checks in Evidence and Drive fail until this game's serve is the one connected.

## Doctor (once per session)

Run `npm run test:studio` first: the stamp exists only after it. Then `execute_luau` with datamodel `Edit`; every line must say `yes`:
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

1. `npm run test:studio` compiles and writes a fresh build stamp. Play can stay on: `Edit` keeps syncing and runs Jest during it.
2. Read `run-jest.luau`, replace `__STAMP__` with the contents of `out/shared/stamp.txt`, and send it alone in one `execute_luau` call (datamodel `Edit`). It waits up to 10 s for Rojo to sync that stamp before it runs Jest.
3. Paste the JSON. Only `"pass": true` passes; it needs a matching stamp, at least one test, and zero failed, pending, todo and errored suites. A stamp mismatch means Studio still had an older build after 10 s: check that this game's `npm run serve` is running and connected.
4. **Break-it check**, for each new or rewritten spec case (a renamed or retuned case counts), in one code-mode script: save the file's text, make the break with `edit` (flip the condition or take out the fix), run steps 1 and 2 (`$` for npm, `tools.mcp__studio__execute_luau` for Jest), and `write` the saved text back in a `finally` block. Then run steps 1 and 2 again and return both verdicts. Without code mode, take the same steps one call at a time. Paste the red JSON, which must name that case, and the green JSON. Commit once, after green.

## Drive (playtest)

1. Check Studio runs the current build: `ReplicatedStorage.TS.stamp.Value` (Edit datamodel) must equal `out/shared/stamp.txt`. Then `start_stop_play` with `is_start: true` and `get_studio_state`; `Client` and `Server` datamodels should be listed.
2. Turn the device simulator off before clicking. With it on, `user_mouse_input` misses by the safe-area inset and still reports Success. The `xbox` device is the exception: it has no inset, so clicks land. Run on `Client`:
   `game:GetService("StudioDeviceSimulatorService"):StopSimulationAsync()`
3. Act like a player: `user_mouse_input` with `datamodel_type: "Client"` and `actions: [{action: "moveTo", instance_path: "LocalPlayer.PlayerGui.HUD.Coins.Collect"}, {action: "mouseButtonClick", mouse_button: "left"}]`. Find the path with `execute_luau` on `Client`. Clicks land at least 0.2 s apart, so rate limits and cooldowns shorter than that are proven by the spec, not here. If a click reports Success and the button didn't fire, send `moveTo`, a 400 ms `wait`, `mouseButtonDown`, a 120 ms `wait` and `mouseButtonUp` instead, and aim with `instance_path`, since raw x/y can land tens of pixels off.
4. **Positive assert:** read the visible effect after the server round trip (a label's `Text`, an instance that appeared) with `execute_luau` on `Client`. The round trip takes a moment, so poll for up to 5 s until the value changes, then paste it. Firing an event by hand only isolates a fault; it never counts as the pass.
5. **Console gate:** `get_console_output`. Count the `Stack Begin` blocks whose script isn't `AssistantCommand` (your own `execute_luau` errors), plus the `Infinite yield` lines. Both counts must be 0. The output has no severity markers, so don't grep for "error". Known noise: `Roblox API services unavailable` (ProfileStore without API access).
6. **To change code mid-playtest:** stop Play, run `npm run test:studio`, wait for the stamp to match in the Edit datamodel, then start Play again. Rojo syncs only into Edit.
7. **Devices:** for each of `samsung_galaxy_a06`, `iphone_17_pro`, `ipad_10th_generation` and `xbox`, run `SetDeviceAsync(id)` on `Client`, wait 0.6 s, then `screen_capture`. Judge layout only: nothing clipped or overlapping. Measure every tappable `AbsoluteSize`; on phones both sides must be at least 44. `screen_capture` shows only the 3D view and PlayerGui, with no notch and no Roblox top bar, so judge those at `iphone_17_pro` from a desktop MCP screenshot of the Studio window.
8. **Two players** (a duel, a trade, what one player can see of another): stop Play, check that about 3 GB of memory is free, and run this on `Edit`:
   `task.spawn(function() game:GetService("StudioTestService"):ExecuteMultiplayerTestAsync(2, {}) end) return "started"`
   Within 30 s `list_roblox_studios` shows three more ids, a server and two clients. It calls them unresponsive, but they answer: `execute_luau` works on `Server` for one id and on `Client` for the other two. Drive each client as above, then close all three with `game:GetService("StudioTestService"):EndTest("done")` on the server.

## UI checks

- **Audit.** Read `ui-audit.luau`, set `LAYERS` (empty audits every ScreenGui but Roblox's TouchGui) and `SELECT` (menu panel paths such as `"Menus.Shop"`), and send it alone on `Client`, once per device after `game:GetService("StudioDeviceSimulatorService"):SetDeviceAsync(id)`. It waits a second for the device switch and opening springs to settle; check its `viewport` matches the device. Open the UI with the simulator off first; it stays open across device switches. For each further state (a toggle flipped, another tab), turn the simulator off, click into that state, and run the four devices again.
  - It flags offscreen elements, tap targets under 44 px on phones, text under 11 px on phones, `TextScaled`, contrast under 4.5:1 (3:1 at 24 px and up) against the nearest opaque backdrop, text over the 3D world with no outline (`UIStroke`) or backing panel, buttons under Roblox's top-bar buttons, buttons over the jump button or thumbstick (and, on HUD layers below displayOrder 10, inside the thumbstick drag zone), and buttons that aren't `Selectable`. Tap and text minimums apply to phones (shorter side under 500 px), and text size includes `UIScale`. Rows inside a ScrollingFrame skip only the placement checks.
  - It also reports `uiDrawcalls`, `smallestTarget` and, for each `SELECT` path, the button gamepad selection would land on (`inside` must be true). `problemCount` is exact; each list shows at most 10.
- **Back.** With a menu open, send ButtonB with `user_keyboard_input` (`{action: "keyPress", key_code: "ButtonB"}`) and assert the menu is gone.
- **Gamepad selection.** This is the test that proves `useGamepadSelect`; the audit's `SELECT` only checks the panel's structure. `SetDeviceAsync("xbox")` makes `PreferredInput` Gamepad, but keyboard input switches it back, so set the device again right before the click (on `xbox` clicks land with the simulator on). Open the menu with a click, assert `GuiService.SelectedObject` is inside it, close it, and assert `SelectedObject` is nil.
- **What Studio can't test:**
  - Gamepad codes sent with `user_keyboard_input` arrive as keyboard input. ContextActionService bindings fire, but D-pad and ButtonA don't move or press anything, and `PreferredInput` flips to KeyboardAndMouse. Call `SetDeviceAsync("xbox")` again before the next click.
  - `VirtualInputManager`'s gamepad methods are blocked for scripts, so D-pad navigation needs a real controller.
  - Never send Escape as a Back key: it opens Roblox's menu. If it was sent, send it again, and check `GuiService.MenuIsOpen` is false.

## Measure (performance)

During Play, read `measure.luau`, set its three settings, and send it alone in one `execute_luau` call. It returns one JSON object, and leaves the camera where it was and the MicroProfiler off.

- **Settings:** `SECONDS` (capture length; the profiler keeps at most 256 frames), `LABELS` (names passed to `debug.profilebegin`) and `VIEWS` (client-only camera viewpoints, six numbers each). Each view takes at least a second, so a call runs for about 15 s under load.
- **Output:**
  - `views[]`: draw calls, triangles, shadow and UI draw calls per viewpoint. Client only; empty on `Server`.
  - `capture`, taken afterwards at the starting camera: `frameMs`, `jobsMs` (heartbeat and simulation work per frame), `gpuMsLastFrame`, `scopes` (ms and calls per frame for each label), `heartbeatMs`, `recvKBps` and `sendKBps` (both read before the capture starts).
  - `"not found"`: the label or job never ran during the capture, or the build with it hasn't synced.
  - `error`: nothing was measured; follow the `hint`.
- How to read the numbers in Studio (refresh cap, one process for client and server, no total client memory, simulator versus hardware): see `../rbx-stack/references/performance.md`.

## Cleanup

Turn the device simulator off with `StopSimulationAsync()`, then `start_stop_play` with `is_start: false`. Leave `npm run serve` running while work continues, and stop it at the end of the session.

Before publishing a place, stop `npm run serve`, run `rojo serve default.project.json` and connect, then check with `execute_luau` that no `.spec` module is left under `ServerScriptService.TS` and no Jest package under `ReplicatedStorage.rbxts_include`. A place published from the test session ships the specs and Jest to clients.

## Gotchas

- Never delete `out/` while `rojo serve` runs. The serve stops watching it, and Studio keeps the old code without any error until you restart the serve and connect again. After a build that failed, Studio has the old code too, so compare the stamp before you trust a result.
- `rojo serve` can crash while `npm install` or `npm ci` replaces `node_modules` (seen on 7.8.1), and Studio then keeps the old code without any error. Stop the serve before an install, then start it and connect again.
- In one `execute_luau` chunk, signal deliveries stop after a `require()` or `pcall()`. Split signal work across calls.
- `execute_luau` freezes Studio until it yields. Yield with `task.wait()` inside long loops.
- With `IgnoreGuiInset`, `AbsolutePosition` is measured from below the top bar, so a HUD near the top shows a negative Y. That is normal.
- A Jest run that outlives its `execute_luau` timeout keeps going in Studio, and every later run waits behind it, so they all seem to hang. Reopen the place instead of trying again.
- Studio caches `require()` for the whole session. `run-jest.luau` runs Jest against a fresh copy of `jest.config` for that reason. Jest reloads the specs and the code under test on every run.
- Each spec file gets its own copy of roblox-ts's RuntimeLib. `src/server/jest.setup.ts` clears the previous copy's `_G` registrations, or the second file fails with "multiple TS runtimes".
- `screen_capture` ignores `camera_position` during Play, because the game sets the camera every frame. Bind a late render step that sets `workspace.CurrentCamera.CFrame` (`RunService:BindToRenderStep(name, Enum.RenderPriority.Last.Value + 1, fn)`), take the shot, then unbind it.
- `close_place` waits 60 s on Studio's save prompt, so call `save_place` first.
- Studio keeps a local mesh or image file it has loaded for the rest of the session. After you regenerate one, give it a new file name, or the place keeps showing the old one.
- `rojo serve` syncs the folder as it is, uncommitted edits included. When two sessions share a folder, a playtest can run the other session's half-done code, so check `git status` before you trust a result.
- Opening a place built from the project brings up a Lighting Technology Migration, which changes the Lighting values. Connecting Rojo puts most of them back, but set `LightingStyle` and `PrioritizeLightingQuality` by hand from `default.project.json`. Do the same after a change to Lighting in the project file, since live sync doesn't apply it to an open place.
- If Studio hangs or won't start, call `save_place` if it still answers, and ask the user before you kill it, since it may hold unsaved work. Then run `flatpak kill org.vinegarhq.Vinegar` and `studio-up` again, which clears the stale lock, and dismiss Auto Recovery with Ignore.
