import type { CombineStates } from "@rbxts/reflex";
import { currencySlice } from "shared/features/currency";

/** Slices both realms hold. The server broadcasts them and the client receives them. */
export const slices = { currency: currencySlice };

export type SharedState = CombineStates<typeof slices>;
