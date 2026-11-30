import { beforeEach, describe, expect, it } from "@rbxts/jest-globals";
import { selectPlayerSave } from "server/data";
import { createServerStore } from "server/store";
import { selectCoins } from "shared/features/currency";
import { COLLECT_AMOUNT, COLLECT_COOLDOWN, createCurrency } from ".";

describe("currency", () => {
	let now = 0;
	let store = createServerStore();
	let currency = createCurrency({ store, clock: () => now });

	beforeEach(() => {
		now = 0;
		store = createServerStore();
		currency = createCurrency({ store, clock: () => now });
		store.loadPlayerSave("1", { coins: 5 });
	});

	it("grants COLLECT_AMOUNT to a loaded player", () => {
		expect(currency.collect("1")).toBe(true);
		expect(store.getState(selectCoins("1"))).toBe(5 + COLLECT_AMOUNT);
	});

	it("refuses a second collect inside the cooldown", () => {
		currency.collect("1");
		now = COLLECT_COOLDOWN - 0.1;
		expect(currency.collect("1")).toBe(false);
		now = COLLECT_COOLDOWN;
		expect(currency.collect("1")).toBe(true);
	});

	it("refuses players whose data has not loaded", () => {
		expect(currency.collect("2")).toBe(false);
		expect(store.getState(selectCoins("2"))).toBeUndefined();
	});

	it("keeps the save document in step with the store", () => {
		currency.collect("1");
		expect(store.getState(selectPlayerSave("1"))).toEqual({ coins: 5 + COLLECT_AMOUNT });
	});
});
