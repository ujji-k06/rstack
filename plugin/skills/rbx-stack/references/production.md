# Production checklist

Walk every section before a game ships or a feature lands. Each unchecked item is fixed, or written into GAME.md: under Gaps when it is not built or fixed yet, under Unverified when it is built but not proven in Studio. An item marked rbx-verify counts only with the main session's Studio evidence.

## UI and input
- [ ] One React root, and one `Layer` per layer (world, HUD, menus, modals, toasts) ordered by `displayOrder`. Template: `src/client/main.client.tsx`, `src/client/app.tsx`.
- [ ] Sizes go through `rem()` and layout through `HStack`/`VStack`. Stack `spacing` and `padding` are raw pixels, so they take `rem(n)` too. Grep features for number literals in `UDim2.fromOffset(` and `new UDim2(`. Template: `src/client/features/currency/index.tsx`.
- [ ] Every tappable element is at least 44 px on both sides at `samsung_galaxy_a06` (rbx-verify: read `AbsoluteSize` in the Client datamodel). Template: `touch()` in `src/client/ui/index.ts`, `minimumRem={8}` in `src/client/main.client.tsx`.
- [ ] Nothing tappable sits under the notch or the Roblox top bar at `iphone_17_pro`, judged from a desktop screenshot of the Studio window (`screen_capture` omits both). `Layer` sets `IgnoreGuiInset`, which gives `ScreenInsets.DeviceSafeInsets`: clear of cutouts, with no inset for the top bar buttons.
- [ ] Primary actions sit within thumb reach on the `samsung_galaxy_a06` screenshot (rbx-verify).
- [ ] Input-specific UI (button hints, touch-only controls) follows `UserInputService.PreferredInput` and listens for changes. Grep for `TouchEnabled`, `KeyboardEnabled`, `GamepadEnabled` and `MouseEnabled` finds no device sniffing.
- [ ] Layout that changes with screen class reads `GuiService.ViewportDisplaySize` (`Small`, `Medium`, `Large`; Large is most TVs), never a device name.
- [ ] Each menu panel sets `SelectionGroup` and uses `useGamepadSelect`; at `xbox`, rbx-verify UI checks show selection landing inside on open and clearing on close. D-pad reachability needs a real controller (`references/ui.md`).
- [ ] rbx-verify's UI audit reports no problems on all four devices with every reachable menu and state on screen, or each remaining one has a written reason.
- [ ] The open menu is one value in a client slice, so only one is open at a time and back closes it on every input. Client-only slices go in `src/client/store.ts`.
- [ ] Components are pure and read one narrow selector per value, never the whole state. Template: `useSelectorCreator(selectCoins, userId)` in `src/client/features/currency/index.tsx`.
- [ ] Values that change every frame (springs, timers, progress) drive bindings, not state. Template: the `useSpring` binding into `uiscale` in the same file.
- [ ] Motion uses the shared `springs` presets, which settle without overshoot when `GuiService.ReducedMotionEnabled` is on. Template: `src/client/ui/index.ts` (reads the setting once, at load).
- [ ] Each action gives feedback on press, before the server answers, and each async view has a loading and an error state. The template has the loading state only (`"..."` until coins load).
- [ ] Colours and fonts come from `theme` in `src/client/ui/index.ts`. Grep features for `Color3.fromRGB` and `new Font(`.
- [ ] Text uses `TextSize`, not `TextScaled`, so `GuiService.PreferredTextSize` can enlarge it (scaled text ignores the setting).

## Server authority and network
- [ ] Client events carry intents, never values the server owns: no `set*` event, no amount, price or balance field. Template: `currencyCollect` in `net.zap` has no data.
- [ ] Every field of every client event in `net.zap` is bounded (number ranges, `string.binary` and array lengths, enums), with no maps and no `unknown`, which Zap passes through unchecked. A `string.utf8 (..N)` field caps bytes at 4N, so its handler rechecks `utf8.len`. An enum field arrives as `nil` when the client sent a value outside the list, so its handler checks for that.
- [ ] Client events use `call: SingleSync`, and each handler drops repeats before any real work, sized by the docs' threat-model question: "What happens if this feature is used 1,000+ times per second?" One Zap packet can carry thousands of copies of an event, and Zap has no throttle. Template: `storeStart` (Reflex ignores a repeat `start`) and `currencyCollect` (the 5 s cooldown in `collect`).
- [ ] Each handler rechecks state on the server before acting (data loaded, cooldown, price, funds, distance). Template: `collect` in `src/server/features/currency/index.ts`.
- [ ] `Touched` and `ProximityPrompt` handlers recheck range and rate on the server: exploiters can fire them at any range or frequency.
- [ ] The server never waits on a client: no `RemoteFunction:InvokeClient`, which yields forever if the client never returns.
- [ ] Game logic lives under `src/server` (ServerScriptService), and `src/shared` holds slices, selectors and types. The docs say never to put logic in ReplicatedStorage or Workspace.
- [ ] Every broadcast slice is public, or `createBroadcaster` filters it per player in `beforeDispatch` and `beforeHydrate` with a spec for the filter. Template: `src/server/main.server.ts` broadcasts every shared slice whole, which holds only while all of it is public.
- [ ] Grep `fireAll`, `fireExcept`, `fireList`, `fireSet` and `FireAllClients`: each call sends only what its recipients may see.
- [ ] Events with `type: Unreliable` carry only data that can be lost, under 1,000 bytes per message.
- [ ] Round and game loops are explicit state machines in a slice (a status field plus actions), so specs can drive them.
- [ ] `RunService.IsStudio()` only swaps in fakes and never skips a check that runs live. Template: the `.Mock` swap in `src/server/main.server.ts`.

## Data and saving
- [ ] Each player has one session-locked ProfileStore session: `StartSessionAsync` cancelled if the player leaves, a kick when loading fails, throws or takes 120 s, a kick on `OnSessionEnd`. Template: `src/server/data/index.ts`.
- [ ] Studio runs `profiles.Mock`, and nothing else touches `DataStoreService`. Template: `src/server/main.server.ts`.
- [ ] Every persisted field is in `PlayerSave` and `DEFAULT_SAVE` (`src/shared/save.ts`) and in `selectPlayerSave` (`src/server/data/index.ts`).
- [ ] Nothing writes `profile.Data` directly. The mirror in `src/server/data/index.ts` replaces it with `selectPlayerSave` on every store change, so a field kept outside the slices is lost, a PurchaseId list included.
- [ ] Loaded data passes a schema check before `store.loadPlayerSave`. The template has none yet, and it dropped `@rbxts/t` along with Remo.
- [ ] A change that renames, removes or retypes a save field bumps a version field and ships a migration with a spec; `profile.Reconcile()` only fills missing keys. The template has no version field yet.
- [ ] Data saves on autosave, on leave and at shutdown. ProfileStore autosaves (every 300 s by default) and binds its own `BindToClose`, and the template ends the session on `PlayerRemoving`. Any other DataStore write needs its own `BindToClose`, which gets 30 s.
- [ ] Code that must save now (receipts, trades) calls `store.flush()` first: Reflex notifies subscribers on the next Heartbeat, so the profile mirror lags a frame.
- [ ] Per-player maps, connections and cooldowns are cleared when the player leaves; grep `src/server` for `new Map<` and find each delete. Template: `currency.forget` in `src/server/main.server.ts`, `unloadPlayer` on session end.
- [ ] Every list in the save has a cap, so a document stays far below the limit of 4,194,304 bytes per key.
- [ ] Features write through the profile, never with a DataStore call per player action. Reads and writes each have a budget of 60 + numPlayers × 40 per minute.
- [ ] `profile.AddUserId(player.UserId)` runs for every profile (ProfileStore's GDPR hook). Template: `src/server/data/index.ts`.
- [ ] Cross-server features (MessagingService) survive lost messages: delivery is not guaranteed, and a message holds at most 1 kB.

## Monetisation
- [ ] `MarketplaceService.ProcessReceipt` is assigned once, in one server script (grep finds one assignment), and handles every developer product.
- [ ] No grant runs from `PromptProductPurchaseFinished`; the docs require `ProcessReceipt`.
- [ ] The receipt handler waits for the player's profile, skips a `PurchaseId` the save already holds, applies the grant and records the `PurchaseId` in one store action, calls `store.flush()`, saves and waits until `profile.LastSavedData` holds the id, then returns `PurchaseGranted`. Any failure returns `NotProcessedYet`. The docs warn that one purchase can run on two servers at once and that `PurchaseGranted` can fail to record.
- [ ] The stored `PurchaseId` list is capped (ProfileStore's developer-products guide keeps the last 100).
- [ ] A spec proves idempotency: the same `PurchaseId` twice grants once.
- [ ] Game pass perks are checked on the server with `MarketplaceService:UserOwnsGamePassAsync`.
- [ ] Paid random items, bought with Robux or with currency bought with Robux, are blocked when `PolicyService:GetPolicyInfoForPlayerAsync(player).ArePaidRandomItemsRestricted` is true.
- [ ] Trading purchased items checks `IsPaidItemTradingAllowed`, subscriptions check `IsEligibleToPurchaseSubscription`, commerce products check `IsEligibleToPurchaseCommerceProduct`, and immersive ads check `AreAdsAllowed`.
- [ ] Policy info is fetched on the server once per player and cached, inside `pcall` with a written failure branch: the call can error, and does with more than 100 calls in flight.

## Safety and policy
- [ ] Every player-written string another player sees is filtered on the server: `TextService:FilterStringAsync(text, fromUserId)`, then `GetNonChatStringForBroadcastAsync()` for everyone or `GetNonChatStringForUserAsync()` for one viewer, each inside `pcall`. When filtering fails, the raw text is never shown. Grep `src/client` for `textbox` and trace each value to the server. Roblox removes games it finds unfiltered.
- [ ] Filtering runs when the player submits, not on each keystroke.
- [ ] Stored player text (pet names, signs) is filtered again when read back, and words generated from random characters are filtered too.
- [ ] Conversation between players goes through `TextChatService`, which filters by itself. Roblox limits text features in games where players hold conversations through anything else.
- [ ] Sharing player-made content (images, captures, posts) is off when `IsContentSharingAllowed` is false; endless feeds and autoplay check `IsEndlessContentLoadAllowed` and `IsEndlessContentAutoplayAllowed`.
- [ ] GAME.md Decisions names the target content maturity rating, and the game's own images, meshes and audio fit it. Roblox Kids accounts (ages 5 to 8) see Minimal or Mild; Select accounts (ages 9 to 15) see up to Moderate.

## Performance
- [ ] Every view is under the budgets in `performance.md` (scene and UI draw calls, triangles, network receive), measured with rbx-verify Measure at the busiest views.
- [ ] No optimisation lands without before-and-after numbers from rbx-verify Measure, cited in the report (the perf playbook).
- [ ] `Workspace.StreamingEnabled` is on. A script can't set it, so check Studio's Properties or read it in an rbx-verify `execute_luau`.
- [ ] Streaming settings follow the docs' recommendations unless a capture says otherwise: `ModelStreamingBehavior` `Improved`, `StreamOutBehavior` `Opportunistic`, `StreamingIntegrityMode` `PauseOutsideLoadedArea`, `EnableSLIMAvatars` `Enabled`, `StreamingMinRadius` 64, `StreamingTargetRadius` 1024.
- [ ] Client code expects any world part to be missing. It finds parts by tag (`CollectionService:GetTagged()` plus `GetInstanceAddedSignal` and `GetInstanceRemovedSignal`), not by fixed `Workspace` paths. Grep `src/client` for `Workspace.` and `WaitForChild(`.
- [ ] No client relies on local-only property or tag changes to streamed parts: the server's values come back when a part streams in again.
- [ ] No model is `Persistent` just to dodge streaming (the docs say overuse hurts performance).
- [ ] Behaviour shared by many instances is one tag handler, not a script copied into each instance.

## Analytics and live ops
- [ ] Onboarding steps call `AnalyticsService:LogOnboardingFunnelStepEvent(player, step, stepName)` on the server, the first on `PlayerAdded`. A step the client reports is range-checked first.
- [ ] Recurring funnels (shop, checkout) use `LogFunnelStepEvent` with a GUID `funnelSessionId` per session.
- [ ] Every currency source and sink calls `AnalyticsService:LogEconomyEvent` with `Enum.AnalyticsEconomyFlowType` (`Source` or `Sink`), the ending balance and an `Enum.AnalyticsEconomyTransactionType` (`IAP` for Robux grants). Not in the template yet: `collect` in `src/server/features/currency/index.ts` is the first source.
- [ ] `AnalyticsService` and `ConfigService` appear only under `src/server`; both are server-only.
- [ ] Analytics events record only from published games, so confirm them in the Creator Hub dashboards after a published session, or write the unverified line.
- [ ] Tuning values (prices, rewards, cooldowns, feature switches) come from Experience Configs through an injected dependency with code defaults: `ConfigService:GetConfigAsync()` can throw on first load, and `GetValue` returns nil for a missing key. Not in the template yet: `COLLECT_AMOUNT` and `COLLECT_COOLDOWN` in `src/server/features/currency/index.ts` are the defaults to move.
- [ ] Each snapshot has a chosen refresh point (`ConfigSnapshot:Refresh()` on `UpdateAvailable`, or between rounds); snapshots never update by themselves.
- [ ] Per-player values (targeting, experiments) use `ConfigService:GetConfigForPlayerAsync(player)`; `GetConfigAsync` ignores targeting.

## Launch
- [ ] `.claude/verify` passes: `rbxtsc`, ESLint, `rojo-doctor check --all` and the ship check (no spec or Jest module in `rojo sourcemap default.project.json`).
- [ ] rbx-verify Jest passes: the stamp matches, at least one test ran, and failed, pending, todo and runtime-error suites are all 0.
- [ ] rbx-verify playtest at `samsung_galaxy_a06`, `iphone_17_pro`, `ipad_10th_generation` and `xbox`: the HUD mounts (Client), state changes after one input (Server), and the console has no `Stack Begin` block outside `AssistantCommand` and no "Infinite yield".
- [ ] The shipped project builds: `rojo build default.project.json -o ship.rbxl` exits 0. Every Studio check runs `test.project.json`, which adds the specs and Jest, so this is the only check of the shipped tree.
- [ ] `git diff -U0 -- '*.spec.ts' | grep '^-.*expect('` is empty, or each removed assertion names the requirement that changed.
- [ ] A real profile has saved in the published place (join, change a value, rejoin); Studio only ever runs `.Mock`.
- [ ] Every uploaded picture, mesh and sound is restricted and has a grant for this game, and loads in the published place for an account with no rights to the asset. Opening one to everyone can't be undone. Prove the whole chain (upload, grant, load) on one picture and one mesh before a batch.
- [ ] Uploaded meshes face the right way in the published place. Roblox turns a GLB half round about its upright axis as it comes in, and the names and sizes still match.
- [ ] The Content Ratings Questionnaire is answered on Creator Hub; without ratings, Roblox restricts who can play.
- [ ] To reach players under 16, the Kids and Select requirements hold: an age-checked and verified creator account, 2-Step Verification, a Minimal, Mild or Moderate rating, the fee or a 2-month Plus or Premium subscription, and a passed evaluation.
- [ ] Developer products meant to sell outside the game are Listed, and the Creator Hub "Monetization > Shop" page shows no ProcessReceipt banner.
- [ ] Every Experience Config the code reads is published, not only staged; staged values reach Studio play sessions only.
- [ ] GAME.md's Unverified section is empty, or each line left there is in the review report for the user to accept.
