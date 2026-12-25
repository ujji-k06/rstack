import { createSelector } from "@rbxts/reflex";
import { Players } from "@rbxts/services";
import type { Profile, Store } from "server/profile-store";
import type { ServerStore } from "server/store";
import { selectCoins } from "shared/features/currency";
import type { PlayerSave } from "shared/save";

/** A player's save document, built from the slices. Each feature that persists data adds its field here. */
export const selectPlayerSave = (userId: string) =>
	createSelector([selectCoins(userId)], (coins): PlayerSave | undefined =>
		coins === undefined ? undefined : { coins },
	);

export interface PlayerDataDeps {
	readonly store: ServerStore;
	/** A ProfileStore, or its `.Mock` in Studio and specs. */
	readonly profiles: Pick<Store<PlayerSave>, "StartSessionAsync">;
}

/** Seconds. */
const LOAD_TIMEOUT = 120;
const LOAD_FAILED = "Your data failed to load. Please rejoin.";

/** Opens a session-locked profile per player, mirrors it into the store, and writes store changes back. */
export function createPlayerData({ store, profiles }: PlayerDataDeps) {
	const sessions = new Map<Player, Profile<PlayerSave>>();

	function load(player: Player) {
		// ProfileStore stops timing a load out once Cancel is passed, and it throws if this server already has the profile
		// open. Without the timer and the pcall, either one leaves the player in the game with no data.
		let settled = false;
		task.delay(LOAD_TIMEOUT, () => {
			if (!settled) player.Kick(LOAD_FAILED);
		});
		const [ok, result] = pcall(() =>
			profiles.StartSessionAsync(`Player_${player.UserId}`, { Cancel: () => player.Parent !== Players }),
		);
		settled = true;
		if (!ok) warn(result);
		const profile = ok ? (result as Profile<PlayerSave> | undefined) : undefined;
		if (!profile) {
			if (player.Parent === Players) player.Kick(LOAD_FAILED);
			return;
		}
		if (player.Parent !== Players) return profile.EndSession();

		profile.AddUserId(player.UserId);
		profile.Reconcile();
		const userId = tostring(player.UserId);
		store.loadPlayerSave(userId, profile.Data);
		const unsubscribe = store.subscribe(selectPlayerSave(userId), (save) => {
			if (save) profile.Data = save;
		});
		profile.OnSessionEnd.Connect(() => {
			unsubscribe();
			sessions.delete(player);
			store.unloadPlayer(userId);
			player.Kick("Your data was opened on another server. Please rejoin.");
		});
		sessions.set(player, profile);
	}

	return {
		start() {
			const added = Players.PlayerAdded.Connect(load);
			for (const player of Players.GetPlayers()) task.spawn(load, player);
			const removing = Players.PlayerRemoving.Connect((player) => {
				// Subscribers run on the next Heartbeat; flush so the last change reaches profile.Data first.
				store.flush();
				sessions.get(player)?.EndSession();
			});
			return () => {
				added.Disconnect();
				removing.Disconnect();
			};
		},
	};
}
