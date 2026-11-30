import { combineProducers } from "@rbxts/reflex";
import { slices } from "shared/store";

/** Shared slices plus any client-only ones (open menu, settings). */
export function createClientStore() {
	return combineProducers({ ...slices });
}

export type ClientStore = ReturnType<typeof createClientStore>;
