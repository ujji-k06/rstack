import type { ServerStore } from "server/store";
import { selectCoins } from "shared/features/currency";

export const COLLECT_AMOUNT = 10;
export const COLLECT_COOLDOWN = 5;

export interface CurrencyDeps {
	readonly store: ServerStore;
	/** Seconds. Injected so specs control time. */
	readonly clock: () => number;
}

export function createCurrency({ store, clock }: CurrencyDeps) {
	// ponytail: cooldowns live in server memory, so rejoining resets them. Persist them if that gets abused.
	const lastCollect = new Map<string, number>();

	/** Grants COLLECT_AMOUNT once the player's data has loaded and the cooldown has passed. */
	function collect(userId: string) {
		if (store.getState(selectCoins(userId)) === undefined) return false;
		const now = clock();
		const last = lastCollect.get(userId);
		if (last !== undefined && now - last < COLLECT_COOLDOWN) return false;
		lastCollect.set(userId, now);
		store.addCoins(userId, COLLECT_AMOUNT);
		return true;
	}

	return { collect, forget: (userId: string) => lastCollect.delete(userId) };
}
