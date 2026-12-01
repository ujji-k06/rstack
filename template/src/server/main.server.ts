import ProfileStore from "@rbxts/profile-store";
import { createBroadcaster } from "@rbxts/reflex";
import { Players, RunService } from "@rbxts/services";
import { createPlayerData } from "server/data";
import { createCurrency } from "server/features/currency";
import * as net from "server/net";
import { createServerStore } from "server/store";
import { DEFAULT_SAVE } from "shared/save";
import { slices } from "shared/store";

// Composition root: the only place that builds dependencies and wires features together.
const store = createServerStore();

const broadcaster = createBroadcaster({
	producers: slices,
	dispatch: (player, actions) => {
		// reflex#31: a batch can arrive empty once filtered.
		if (actions.size() > 0) net.storeDispatch.fire(player, actions);
	},
	hydrate: (player, state) => net.storeHydrate.fire(player, state),
});
// Reflex ignores a repeat start, so a spammed storeStart costs one table lookup.
net.storeStart.setCallback((player) => broadcaster.start(player));
store.applyMiddleware(broadcaster.middleware);

const profiles = ProfileStore.New("PlayerData", DEFAULT_SAVE);
createPlayerData({ store, profiles: RunService.IsStudio() ? profiles.Mock : profiles }).start();

const currency = createCurrency({ store, clock: os.clock });
// The feature's cooldown drops a spammed collect before it does any work.
net.currencyCollect.setCallback((player) => currency.collect(tostring(player.UserId)));
Players.PlayerRemoving.Connect((player) => currency.forget(tostring(player.UserId)));
