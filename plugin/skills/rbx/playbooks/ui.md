# Playbook: UI

For a new screen, menu, HUD element or modal, or for fixing how existing UI looks, fits or navigates. Read `../rbx-stack/references/ui.md` first: it holds the layers, the menu and Back code, the screen regions and the text rules.

1. Write the surface down: its kind (HUD element, menu, modal or toast), the player's job there in one line, the data it reads (selectors), the intents it sends (events), and every state it can be in (loading, empty, error, normal, waiting on the server).
2. **Agree the look first** if it's still open. Put 4 to 8 clearly different drafts at real size on one numbered page, beside the user's reference if they gave one, and let them pick. Then draft the pick on one to three screens, beside today's where there is one, and wait for a yes, even when one shared piece would change every screen. Put nothing in the game before that yes. If the user named exactly what they want, mark this step done.
3. Plan it in text before code: the Layer and displayOrder; where it sits relative to the top bar, the touch controls and the player's thumbs; a tree of stacks with rem sizes; the one primary action. For a menu, how it opens (a HUD button) and how it closes (a Close button and ButtonB).
4. If it's a menu and `src/client/store.ts` has no `menu` slice yet, add the menu slice, `navigation.ts` and the `app.tsx` wiring from the reference. Otherwise add the new name to `MenuName`.
5. Build it in `src/client/features/<name>/index.tsx`:
   - a pure component: data through narrow selectors, actions out through callback props
   - the kit only through `client/ui` (add exports to its barrel when you need more of the kit)
   - sizes from `rem()`, tappable sizes through `touch()`, colours and fonts from `theme` (add tokens there), motion from `springs`, per-frame values through bindings
   - menu panels: `Active`, `SelectionGroup`, `useGamepadSelect`, a visible Close button; a modal also gets its own `useBack` name
   - a child that comes and goes inside a stack: toggle its `visible` (see the canon's Traps)
   - every state from step 1, and feedback on press

   Mount it in `app.tsx`. If the UI needs new server behaviour, build that part with `feature.md`.
6. Run `.claude/verify`, then send the change to the `rstack:rbx-reviewer` agent and fix its critical items.
7. In Studio: rbx-verify Launch, then Drive steps 1 to 4. Open it the way a player would and assert what it shows; for UI with no server round trip, assert the visible change itself. Then rbx-verify UI checks: the audit on all four devices for each reachable state, the Back test, and the gamepad selection test. Paste the JSON, and list each screenshot with what it shows. `problemCount` must be 0, or each remaining problem gets a written reason (for example, text over an image backdrop the audit can't read).
8. Judge the screenshots as a player would: the primary action stands out, nothing important is cut off or hidden behind another layer, text is readable at the phone size, and the HUD doesn't crowd the play area. After a change to a shared piece, open every screen that uses it, at each size and in every colour mode, and check that each picture shows the screen you asked for. Before you say high contrast or reduced motion works, compare the whole screen with the normal one.
9. Write under Unverified what Studio couldn't show: D-pad navigation between the menu's buttons always needs a real controller, plus any state you couldn't reach in a playtest. One line each, naming the surface. Update GAME.md's feature line, then commit.

**Reply:** the surface and its states; the layout plan; files changed; the audit verdict per device (problem count, UI draw calls, smallest tap target); the Back and gamepad selection results; what the screenshots showed; the lines added under Unverified.
