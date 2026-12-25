# UI reference

How menus, navigation and screen layout work in an rstack game, for the ui playbook. The code below compiles and was playtested in Studio; copy it rather than rewriting it.

## Layers

One React root renders one `Layer` (a ScreenGui with `IgnoreGuiInset`) per surface, in `src/client/app.tsx`:

| Layer | displayOrder | Holds |
|---|---|---|
| HUD | 1 | always-on controls and readouts |
| Menus | 10 | the one open menu |
| Modals | 20 | confirmations that block the menu under them |
| Toasts | 30 | short notices that never take input |

## Menu state and Back

Which menu is open is client-only state: one value, so only one menu is open at a time. The broadcast receiver merges server state into the client store key by key, so client slices survive hydration. The first time a game gets a menu, merge this into its `src/client/store.ts`: add `MenuName`, the `menu` slice and `selectOpenMenu`, export `ClientState`, and add `menu` to `combineProducers` next to any client slices already there. Then grow `MenuName` with each menu.

`src/client/store.ts` as it ends up in a game with no other client slices. The template's `useSelector` hooks and their imports stay as they are, and aren't shown:
```ts
import { combineProducers, createProducer, type InferState } from "@rbxts/reflex";
import { slices } from "shared/store";

/** Every menu in the game. One is open at a time; opening another replaces it. */
export type MenuName = "shop";

const menu = createProducer(
	{ open: undefined as MenuName | undefined },
	{
		openMenu: (state, name: MenuName) => (state.open === name ? state : { ...state, open: name }),
		closeMenu: (state) => (state.open === undefined ? state : { ...state, open: undefined }),
	},
);

/** Shared slices plus client-only ones. The broadcast receiver merges server state without touching these. */
export function createClientStore() {
	return combineProducers({ ...slices, menu });
}

export type ClientStore = ReturnType<typeof createClientStore>;
export type ClientState = InferState<ClientStore>;

export const selectOpenMenu = (state: ClientState) => state.menu.open;
```

`src/client/ui/navigation.ts`, exported from `src/client/ui/index.ts` with `export { useBack, useGamepadSelect } from "./navigation";`:
```ts
import { useEffect, useLayoutEffect } from "@rbxts/react";
import { ContextActionService, GuiService, UserInputService } from "@rbxts/services";

/**
 * While enabled, the gamepad's B button runs onBack. Touch and mouse players need a
 * visible close button as well. Escape stays unbound: it opens Roblox's own menu.
 * Give each surface its own name: the most recently bound one gets B first, so a modal
 * over a menu closes before the menu does.
 */
export function useBack(name: string, enabled: boolean, onBack: () => void) {
	useEffect(() => {
		if (!enabled) return;
		const action = `back.${name}`;
		ContextActionService.BindActionAtPriority(
			action,
			(_, state) => {
				if (state === Enum.UserInputState.Begin) onBack();
				return Enum.ContextActionResult.Sink;
			},
			false,
			Enum.ContextActionPriority.High.Value,
			Enum.KeyCode.ButtonB,
		);
		return () => ContextActionService.UnbindAction(action);
	}, [name, enabled, onBack]);
}

/**
 * Moves gamepad selection into a menu when it opens, and out again when it closes.
 * A layout effect, so the cleanup runs before React removes the menu: otherwise Roblox
 * moves selection to the nearest HUD button and the player's stick drives the UI.
 */
export function useGamepadSelect(container: GuiObject | undefined) {
	useLayoutEffect(() => {
		if (!container || UserInputService.PreferredInput !== Enum.PreferredInput.Gamepad) return;
		GuiService.Select(container);
		return () => {
			if (GuiService.SelectedObject?.IsDescendantOf(container)) GuiService.SelectedObject = undefined;
		};
	}, [container]);
}
```

`src/client/app.tsx` wires them: the HUD button opens a menu, `useBack` closes whichever is open, and the Menus layer renders only the open one. `ShopMenu` is the example menu, described under "A menu panel". A modal over a menu calls `useBack` with its own name: the most recently bound action gets B first, which Studio confirmed.
```tsx
import React from "@rbxts/react";
import { useProducer } from "@rbxts/react-reflex";
import { Coins } from "client/features/currency";
import { ShopMenu } from "client/features/shop";
import { type ClientStore, selectOpenMenu, useSelector } from "client/store";
import { Layer, theme, touch, useBack, useRem } from "client/ui";

export interface AppProps {
	readonly userId: string;
	readonly onCollect: () => void;
}

/** One root: the HUD, then one Layer that shows whichever menu is open. */
export function App({ userId, onCollect }: AppProps) {
	const rem = useRem();
	const open = useSelector(selectOpenMenu);
	const { openMenu, closeMenu } = useProducer<ClientStore>();
	useBack("menu", open !== undefined, closeMenu);

	return (
		<>
			<Layer name="HUD" displayOrder={1}>
				<Coins userId={userId} onCollect={onCollect} />
				<textbutton
					key="ShopButton"
					Text="Shop"
					FontFace={theme.font}
					TextColor3={theme.text}
					TextSize={rem(1.5)}
					BackgroundColor3={theme.surface}
					AnchorPoint={new Vector2(1, 0.5)}
					Position={new UDim2(1, -rem(1), 0.5, 0)}
					Size={UDim2.fromOffset(touch(rem(8)), touch(rem(3)))}
					Event={{ Activated: () => openMenu("shop") }}
				/>
			</Layer>
			<Layer name="Menus" displayOrder={10}>
				{open === "shop" && <ShopMenu userId={userId} onClose={closeMenu} />}
			</Layer>
		</>
	);
}
```

## A menu panel

The verified shop panel is a `frame` that:
- keeps itself in state for the hook: `const [panel, setPanel] = useState<Frame>()`, `ref={setPanel}`, `useGamepadSelect(panel)`
- sets `Active={true}`, so taps and drags on the panel don't reach the camera, and `SelectionGroup={true}`, so gamepad selection stays inside it
- opens with a spring: `const [scale, scaleSpring] = useSpring(0.9, springs.responsive)`, `<uiscale Scale={scale} />`, `useEffect(() => scaleSpring.setGoal(1), [])`
- sizes every row with `touch(rem(3))`, and ends with a visible Close button wired to `onClose`
- takes `userId` and `onClose` as props and reads its data with `useSelectorCreator`. If its parent already reads a value, pass it down as a prop instead of selecting it twice.

Inside a stack, toggle a child's `visible` rather than rendering it conditionally (see the canon's Traps).

## Screen regions

Measured in Studio. `AbsolutePosition` is measured from below the 58 px top bar, so add `GuiService:GetGuiInset()` to get screen coordinates.

- **Roblox top bar:** `GuiService.TopbarInset` is the free part of the top 58 px. Roblox's buttons take the left 164 px of it, and any space right of `TopbarInset.Max`. Nothing tappable goes there.
- **Touch controls:** the thumbstick sits bottom left and the jump button bottom right (70 px, about 20 px from the corner on a Galaxy A06). Keep tappable HUD clear of both. Dragging anywhere in `DynamicThumbstickFrame`, most of the lower-left quarter, starts the thumbstick.
- **Notch:** in landscape the iPhone 17 Pro gives up about 60 px on each side (874 px screen, 749 px viewport). Layers use `DeviceSafeInsets`, so content stays clear, but check edge-hugging HUD on the iPhone screenshot.
- **Thumb reach:** primary HUD actions go on the right or left edge at mid height, above the touch controls. Menus sit centred.

## Input

- **Back** is ButtonB through `useBack`, plus a visible Close button for touch and mouse. Escape belongs to Roblox: it opens Roblox's menu, so never bind it.
- **Gamepad selection:** `SelectionGroup` on each menu panel and `useGamepadSelect` on open. Every GuiButton keeps `Selectable` true (the default).
- **Button hints** (for example "B Close" or "Tap") follow `UserInputService.PreferredInput`. Never sniff the device with `TouchEnabled` or `GamepadEnabled`.
- Screen class: `GuiService.ViewportDisplaySize` (Small, Medium, Large) when layout must change between phone, tablet and TV.

## Text and colour

- `TextSize` from `rem()`, never `TextScaled`: scaled text ignores the player's text-size setting (`GuiService.PreferredTextSize`).
- At least 11 px on phones, Apple's smallest text style. With `minimumRem` 8, that is `rem(1.375)`.
- Contrast between text and its background: at least 4.5:1, or 3:1 for text 24 px and up (WCAG AA). Colours come from `theme`; add a token there instead of inlining a colour.
- Never carry meaning by colour alone: pair it with text or an icon.

## Motion and states

- Entrances and feedback use the `springs` presets, which settle without overshoot when reduced motion is on. Per-frame values go through bindings.
- Every data-driven view has a loading state (the selector returns `undefined` until hydrate), an empty state, and an error state if the data can fail. Buttons react on press, before the server answers.
- Lists that can outgrow the panel go in `VStackScrolling` or `ScrollingFrame`, keyed by a stable id.
