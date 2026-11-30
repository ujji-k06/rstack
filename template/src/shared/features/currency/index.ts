import { createProducer } from "@rbxts/reflex";
import type { PlayerSave } from "shared/save";
import type { SharedState } from "shared/store";

export interface CurrencyState {
	/** Coins by user id. A missing entry means the player's data has not loaded. */
	readonly coins: { readonly [userId: string]: number | undefined };
}

const initialState: CurrencyState = { coins: {} };

export const currencySlice = createProducer(initialState, {
	loadPlayerSave: (state, userId: string, save: PlayerSave) => ({
		...state,
		coins: { ...state.coins, [userId]: save.coins },
	}),
	unloadPlayer: (state, userId: string) => ({ ...state, coins: { ...state.coins, [userId]: undefined } }),
	addCoins: (state, userId: string, amount: number) => {
		const balance = state.coins[userId];
		return balance === undefined ? state : { ...state, coins: { ...state.coins, [userId]: balance + amount } };
	},
});

export const selectCoins = (userId: string) => (state: SharedState) => state.currency.coins[userId];
