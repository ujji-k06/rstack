---
name: rbx-stack
description: Conventions for roblox-ts game code (Reflex, React and rem, Zap, ProfileStore, Jest). Use when writing or reviewing it.
---

## Stack
- The pin is the game's `package-lock.json`. Runtime dependencies in `package.json` are exact versions: keep them exact, and check drift with `npm outdated`.
- Build and lint: roblox-ts ^3.0.0, typescript ^5.9.3, eslint ^10.17.0 (flat config), eslint-plugin-roblox-ts ^1.5.0, eslint-plugin-jest 29.18.3, prettier ^3.10.3. Rojo 7.8.1 comes from the global rokit, not the game. Zap 0.6.29 comes from the game's `rokit.toml`: run `rokit install` after cloning.
- UI: @rbxts/react and @rbxts/react-roblox 17.3.13-ts.1, @rbxts-ui/rem 2.4.2, layout 8.0.0 and primitives 2.7.0 (exact peers theme 2.3.1 and utils 2.4.1), @rbxts/ripple 0.10.2, @rbxts/react-ripple 3.0.1.
- State: @rbxts/reflex 4.3.1, @rbxts/react-reflex 0.3.7, @rbxts/pretty-react-hooks 0.7.0.
- Net: Zap 0.6.29, a code generator with no npm package (see Net). Data: ProfileStore, copied into `src/server/profile-store` from upstream commit `45c9847`, because the npm package's `StartSessionAsync` throws when MessagingService fails. Tests: @rbxts/jest and @rbxts/jest-globals 3.21.0-ts.1. Also @rbxts/services 1.6.0, @rbxts/set-timeout 1.1.2.
- `overrides` in `package.json` pins @rbxts-js/react-is to React's version, so move the two together.
- `.claude/verify` runs on Stop: `scripts/net.mjs` (runs `zap`, and keeps the old files when only the order of their blocks changed), `npx rbxtsc`, `npx eslint src`, `rojo-doctor check --all`, a check for nested npm copies and the ship check. Any failure blocks done.
- No DI framework (plain factories). No @rbxts-ui/components: it is built on the ripple 0.9 API.
- Reflex, not Charm, until June 2027. Features touch the store only through exported selectors and actions, so a swap stays inside the store files.

## Layout and boundaries
- Realm-first: `src/shared`, `src/server`, `src/client`, each with `features/<name>/`. Rojo maps `out/server` to ServerScriptService.TS, `out/shared` to ReplicatedStorage.TS, `out/client` to StarterPlayerScripts.TS (`default.project.json`).
- Plumbing: `src/shared/store/index.ts` (`slices`, `SharedState`), `net.zap`, `src/shared/save.ts`, `src/server/store.ts`, `src/server/data/index.ts`, `src/server/profile-store`, `src/client/store.ts`, `src/client/ui/index.ts`, `src/client/app.tsx`.
- `src/server/main.server.ts` and `src/client/main.client.tsx` are the composition roots: the only files that import the net modules, build dependencies (store, profile store, clock) and wire features to events and to each other.
- Stores are factories (`createServerStore`, `createClientStore`) returning a fresh combined producer per call, never a module-level singleton.
- ESLint `no-restricted-imports` on `src/*/features/**` (`eslint.config.mjs`) bans:
  - `../*`: "Leave a feature through an absolute path to another feature's index."
  - `*/features/*/*`: "Import the feature's index, not its internals."
  - So use `./x` inside a feature and `shared/features/currency` from outside, never a file under it.
- roblox-ts `noServerImport` fails the build when shared or client code imports a server file ("Cannot import a server file from a shared or client location!"). Code both realms need goes in `src/shared`.
- Only `src/client/ui/index.ts` imports `@rbxts-ui/*`. Everything else imports `client/ui`, so a kit swap touches one file.

## Feature anatomy
Copy `currency`, the reference feature.
- `src/shared/features/<name>/index.ts`: state interface, `createProducer` slice, selector factories.
- `src/server/features/<name>/index.ts`: `createX(deps: XDeps)` with a readonly deps interface (`store`, `clock`, random, configs). It returns its API (`collect`, `forget`) and exports tuning constants for the spec (`COLLECT_AMOUNT`, `COLLECT_COOLDOWN`). A factory that connects signals exposes `start()` returning a cleanup, as `createPlayerData` does (`src/server/data/index.ts`).
- `src/server/features/<name>/<name>.spec.ts`: the feature's one spec file.
- `src/client/features/<name>/index.tsx`: components that take ids and callbacks as props.
- Mark a deliberate shortcut with a `// ponytail:` comment that says when to revisit it (`src/server/features/currency/index.ts`).

Adding feature `<name>`:
1. Create the three feature folders above.
2. `src/shared/store/index.ts`: add the slice to `slices`. Both stores and the broadcaster read this map.
3. Persisted fields: add them to `PlayerSave` and `DEFAULT_SAVE` in `src/shared/save.ts`, and to `selectPlayerSave` in `src/server/data/index.ts`.
4. `net.zap`: the feature's intent events, named `<feature><Intent>` (`currencyCollect`). Run `zap` to regenerate the net modules.
5. `src/server/main.server.ts`: build it with its deps, set its events' callbacks, call its per-player cleanup on `PlayerRemoving`.
6. `src/client/app.tsx`: mount it in a `Layer`. `src/client/main.client.tsx`: pass event fires down as props.
7. `GAME.md`: one line under Features.

## State (Reflex)
- Terse, normalised state keyed by the userId string (`tostring(player.UserId)`): `{ readonly [userId: string]: T | undefined }`. A missing entry means the data has not loaded: server code refuses to act and the UI shows a placeholder (`currency` in all three realms).
- Reducers are pure: spread into a new object, and return `state` itself for a no-op (`addCoins`).
- `combineProducers` runs every slice's action of the same name, so `loadPlayerSave(userId, save)` and `unloadPlayer(userId)` are shared lifecycle actions. Every per-player slice implements both.
- Keep userId the first argument of every per-player action; the privacy filter relies on it.
- Selectors are factories: `selectCoins = (userId) => (state: SharedState) => state.currency.coins[userId]`. Server code reads `store.getState(selectCoins(id))`; components call `useSelectorCreator(selectCoins, id)` from `client/store`, which memoises per argument list.
- A selector that builds a table goes through `createSelector` (`selectPlayerSave`). Subscribers compare by reference, so an unmemoised one fires on every change, and Reflex warns in Studio that it "returns conflicting values for the same input".
- Listeners run on the next Heartbeat (`Heartbeat:Once` in Reflex's `createProducer`). `getState` is always current; call `store.flush()` when a subscriber's effect must have happened now.
- Only shared slices sync. Client-only slices (open menu, settings) go in `src/client/store.ts`.
- Server (`main.server.ts`): `createBroadcaster({ producers: slices, dispatch, hydrate })`, `net.storeStart.setCallback((player) => broadcaster.start(player))` (Reflex ignores a repeat `start`), `store.applyMiddleware(broadcaster.middleware)`.
- Client (`main.client.tsx`): `createBroadcastReceiver({ start })`, wired to `net.storeDispatch` and `net.storeHydrate` (their `unknown` data cast to `BroadcastAction[]` and `SharedState`), then `store.applyMiddleware(receiver.middleware)`.
- Empty-batch guard (reflex#31): when `beforeDispatch` drops every action for a player, the broadcaster still flushes an empty list to them. `dispatch` fires the event only when `actions.size() > 0`.
- Privacy filter: the template sends every slice to every player. Once a slice holds data other players must not see, add `beforeDispatch` (return `undefined` when `action.arguments[0]` is another player's userId) and `beforeHydrate` (return a copy without other players' entries; never mutate the state it receives). Export the filter from server code and spec it.

## Net (Zap)
- `net.zap` declares every event. `zap` generates `src/server/net.luau` and `src/client/net.luau` with `.d.ts` types (`opt typescript`, camelCase API). Commit the generated files and never edit them by hand.
- Events carry intents, never values: `event currencyCollect` has no `data`, and the server decides the amount. No `setCoins`.
- Bound every field of a client event: `u8 (1..8)`, `string.binary (..32)`, `u16[..10]`. Zap asserts the bounds as it reads a packet, so a bad value errors before its callback runs and drops the rest of that packet. `string.utf8 (..N)` only caps the bytes at 4N and checks the encoding, so recheck `utf8.len` in the handler when the character count matters. An enum value outside the list arrives as `nil` with no error, so the handler checks for that. Maps can't be bounded: send a bounded array. A client event never carries `unknown`, which Zap passes through unchecked. Server events may, as the store sync does.
- Zap has no throttle, and one packet can carry thousands of copies of an event. Client events take `call: SingleSync`, so each copy costs a plain call (an async callback spawns a thread per copy), and their handlers drop repeats before any real work, as Reflex's `start` and the `collect` cooldown do. A sync callback must never yield (undefined behaviour) or error (the rest of the packet is dropped); a handler that has to yield takes `SingleAsync` and pays the thread per copy. Server events use `SingleAsync`.
- Reliable events share `ReplicatedStorage.ZAP.ZAP_RELIABLE`. Each `type: Unreliable` event gets its own `ZAP_UNRELIABLE_<n>`.
- Only the roots import the net modules. Server: `net.currencyCollect.setCallback((player) => currency.collect(tostring(player.UserId)))`. Client: `onCollect={() => net.currencyCollect.fire()}`.

## Data (ProfileStore)
- `createPlayerData({ store, profiles })` (`src/server/data/index.ts`) is the only code that touches profiles. `main.server.ts` passes `profiles.Mock` when `RunService.IsStudio()`; Mock data lives in a fake DataStore that is forgotten at shutdown.
- On join: `StartSessionAsync` (cancelled if the player leaves; a timer kicks after 120 s), `AddUserId`, `Reconcile()`, `store.loadPlayerSave(userId, profile.Data)`, then a subscription to `selectPlayerSave(userId)` that assigns `profile.Data = save`.
- The store is the source of truth and replaces `profile.Data` whole whenever the save selector changes. Never write `profile.Data` anywhere else: anything persisted, a purchase log included, is slice state that `selectPlayerSave` returns.
- `Reconcile()` only fills missing keys from `DEFAULT_SAVE`. A rename or type change needs a migration, and a migration gets a spec.
- A failed load kicks ("Your data failed to load"). `OnSessionEnd` unsubscribes, dispatches `unloadPlayer` and kicks ("opened on another server"). `PlayerRemoving` calls `EndSession`.
- ProcessReceipt (not in the template yet): set it once, from `main.server.ts`, through an API that `createPlayerData` exposes.
  1. No active profile: return `NotProcessedYet`.
  2. If the purchase log in the store lacks `PurchaseId`, dispatch one action that grants the product and records the id.
  3. `store.flush()` so the subscription copies the save into `profile.Data`, then `profile.Save()`.
  4. Wait on `OnAfterSave` until `profile.LastSavedData` holds the id, then return `PurchaseGranted`. If the session ends first, return `NotProcessedYet`.

## UI
- One root: `createRoot(new Instance("Folder"))` renders `createPortal(<StrictMode><ReflexProvider><RemProvider><App />…, PlayerGui)` (`src/client/main.client.tsx`). No other `createRoot`.
- `App` (`src/client/app.tsx`) holds one `Layer` per surface: HUD at `displayOrder={1}`; menus, modals and toasts each get a Layer with a higher displayOrder. A Layer is a ScreenGui with ResetOnSpawn false and IgnoreGuiInset true. Menus: one client `menu` slice, `useBack` and `useGamepadSelect` (`references/ui.md`).
- `<RemProvider minimumRem={8} maximumRem={math.huge}>`. The defaults (6 and 14) cap rem at 14 on every screen, and at 6 the Collect button measured 48x18 px on phones.
- Size everything with `const rem = useRem()`: `rem(2)` is two rem in pixels. Wrap every tappable width and height in `touch()`, which floors at 44 px: `touch(rem(3))`.
- `HStack` and `VStack` `spacing` and `padding` are raw pixels: pass `rem(0.5)`, never `0.5`.
- Colours and the font come from `theme`, motion from `springs` (`gentle`, `responsive`, `bubbly`), both in `src/client/ui/index.ts`. With `GuiService.ReducedMotionEnabled` on, every preset is a fast spring with no overshoot. Add presets there, not in components.
- Animate through bindings: `const [scale, scaleSpring] = useSpring(1, springs.bubbly)`, `<uiscale Scale={scale} />`, then `scaleSpring.impulse()` or `setGoal()` in an effect. Per-frame values never pass through React state.
- Components are pure: data in through one narrow selector (`useSelectorCreator(selectCoins, userId)`), actions out through callback props. They import no net module and build no store.
- Primitives (`Text`, `Frame`) take camelCase props and `name`; host elements (`textbutton`, `uicorner`) take Roblox PascalCase props, `Event={{ Activated }}` and `key`. Both set the instance Name that playtest asserts look up (`PlayerGui.HUD.Coins.Collect`).

## Tests
- Policy: the five Testing policy lines in the game's `CLAUDE.md`. Follow them; they are not repeated here.
- Specs sit next to their server feature as `<name>.spec.ts`. `src/server/jest.config.ts` matches `**/*.spec` and the runner searches only ServerScriptService.TS, so a spec under `src/shared` or `src/client` never runs.
- Shape (`currency.spec.ts`): import from `@rbxts/jest-globals`; in `beforeEach` build `createServerStore()` and the feature with a fake clock (`let now = 0`, `clock: () => now`), and load a player with `store.loadPlayerSave("1", …)`; call the public API imported from `"."`; assert through selectors.
- Call `store.flush()` before asserting on anything a subscription does.
- `src/server/jest.setup.ts` exists because Jest loads a fresh roblox-ts RuntimeLib per spec file, and each copy refuses modules another copy registered in `_G` ("Invalid module access! multiple TS runtimes"). It clears Instance keys from `_G` before each file, through `setupFiles` in `jest.config.ts`. It must end `export = undefined`: Jest needs exactly one return value, and `export {}` returns none.
- Studio caches `jest.config` (native require) for the session; rbx-verify's runner swaps in a clone each run so config edits apply.
- `default.project.json` ignores `**/*.spec.luau`, `**/jest.*.luau` and the Jest packages; `npm run serve` writes `test.project.json` without those ignores. The ship check in `.claude/verify` fails if a spec or Jest name reaches the shipped sourcemap.
- Run specs with the rbx-verify skill. `npm run test:studio` compiles and writes the build stamp; only a stamp-matched `pass: true` counts. Jest runs in the Edit datamodel, with no Play.

## Traps
Each line names what catches it.
- Deep import into a feature, or `../` out of one. Lint: `no-restricted-imports`.
- Shared or client code importing server code. Compile: `noServerImport`.
- Package from a new npm scope. Compile: `noRojoData`. Map the scope in `default.project.json` and add it to `typeRoots`.
- Test-only package shipping in the place. The ship check, for names matching spec or jest only; add others to `globIgnorePaths`.
- `useSpring` from pretty-react-hooks (removed in 0.7.0), or ripple 0.9 calls such as `to` and `set`. Compile.
- `useBindingState` or `useBindingListener` from pretty-react-hooks, which crash the UI on mount. Lint: `no-restricted-imports`.
- `useSelector` or `useSelectorCreator` from react-reflex, which can leave an old value on screen after the selector changes. Lint: `no-restricted-imports`. Use the ones in `client/store`.
- `StartSessionAsync` without its timer and `pcall`. Nothing: passing `Cancel` turns off ProfileStore's 120 s limit, and the call throws if this server already has the profile open, so either one strands the player with no data and no kick. Studio's Mock ignores `Cancel`, so a playtest can't show it.
- `setTimeout` and `task.delay` given milliseconds. Nothing: both take seconds.
- @rbxts-ui/components installed. Nothing: its `*` peer range hides the ripple clash, so remember it.
- @rbxts-ui/layout 10, which loads ripple 0.9 code from theme and crashes before the HUD mounts. rbx-verify's playtest; `.claude/verify` passes it.
- An npm copy nested inside another package. It never loads, because Luau packages require each other as siblings. `.claude/verify`.
- `@rbxts-ui` imported outside `client/ui`. Nothing: remember it.
- RemProvider without `minimumRem` and `maximumRem`, or a tap target under 44 px. rbx-verify device screenshots.
- Stack `spacing` or `padding` passed in rem units. rbx-verify device screenshots.
- A conditionally rendered stack child reappears at the end of the row (LayoutOrder ties). Toggle `visible`, or set `layoutOrder` on every child.
- A child React adds after its parent's first render is parented last, and children added together can come out reversed, so at equal `ZIndex` a late plate can cover its own label. Nothing: give overlapping siblings their own `ZIndex`.
- Empty broadcast batch (reflex#31). Nothing: keep the `size() > 0` guard.
- Per-player data reaching other clients. The privacy filter spec.
- Unmemoised table selector. Reflex's Studio warning.
- Asserting on a subscription without `store.flush()`. The spec fails.
- Client event that sends a value instead of an intent, or carries `unknown`, a map, an unbounded field or an enum used without a `nil` check. Nothing: remember it.
- `string.utf8 (..N)` read as a character cap. Nothing: it caps bytes at 4N, so recheck `utf8.len`.
- Client event left on `SingleAsync`, or a `SingleSync` callback that yields or errors. Nothing: remember it.
- `net.zap` edited without regenerating. `.claude/verify` runs `zap` first, so the build uses fresh modules and the regenerated files show in `git status`.
- Writing `profile.Data` directly. Nothing: remember it; the next save change overwrites it.
- Save field missing from `DEFAULT_SAVE` or `selectPlayerSave`. Compile: the `PlayerSave` type.
- Double grant of a purchase. The purchase idempotency spec.
- `PurchaseGranted` returned before the save lands. Nothing: follow the four steps.
- Per-player server memory (cooldown maps) kept after leave. Nothing: call the feature's cleanup on `PlayerRemoving`.
- Module-level store, or a net module imported outside the roots. Nothing: remember it.
- Spec outside `src/server`. Nothing: it silently never runs.
- Mocks, skips, focused or todo tests, snapshots, assertion-free or conditional expects. Lint, and `noInlineConfig` blocks disable comments in specs.
- Stale Studio code passing. rbx-verify's build stamp.
- `jest.setup.ts` without `export = undefined`. rbx-verify: the run fails.
