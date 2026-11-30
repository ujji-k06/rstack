import { combineProducers } from "@rbxts/reflex";
import { slices } from "shared/store";

/** A fresh store each call, so every spec starts clean. */
export function createServerStore() {
	return combineProducers({ ...slices });
}

export type ServerStore = ReturnType<typeof createServerStore>;
