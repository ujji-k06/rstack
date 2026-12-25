import { useEffect, useMemo, useRef, useState } from "@rbxts/react";
import { useProducer } from "@rbxts/react-reflex";
import { combineProducers, type InferState } from "@rbxts/reflex";
import { slices } from "shared/store";

/** Shared slices plus any client-only ones (open menu, settings). */
export function createClientStore() {
	return combineProducers({ ...slices });
}

export type ClientStore = ReturnType<typeof createClientStore>;
type ClientState = InferState<ClientStore>;

/**
 * Reads the store and redraws when the selected value changes. react-reflex's own hook compares each change with the last
 * one its subscription saw, which a new selector doesn't reset, so it can leave an old value on screen.
 */
export function useSelector<T>(selector: (state: ClientState) => T): T {
	const store = useProducer<ClientStore>();
	const state = store.getState();
	const value = selector(state);
	const drawn = useRef({ state, selector, value });
	const [, redraw] = useState({});

	const check = () => {
		const last = drawn.current;
		const now = store.getState();
		if (now !== last.state && last.selector(now) !== last.value) redraw({});
	};
	useEffect(() => {
		drawn.current = { state, selector, value };
		// The store may have changed since this draw began.
		check();
	});
	useEffect(() => store.subscribe(check), [store]);

	return value;
}

/** `useSelector` for a selector factory. It builds the selector again only when the factory or an argument changes. */
export function useSelectorCreator<T, Args extends unknown[]>(
	creator: (...args: Args) => (state: ClientState) => T,
	...args: Args
): T {
	return useSelector(useMemo(() => creator(...args), [creator, ...args]));
}
