import ProfileStore from "@rbxts/profile-store";
import { createBroadcaster } from "@rbxts/reflex";
import { Players, RunService } from "@rbxts/services";
import { createPlayerData } from "server/data";
import { createCurrency } from "server/features/currency";
import { createServerStore } from "server/store";
import { createAppRemotes } from "shared/remotes";
import { DEFAULT_SAVE } from "shared/save";
import { slices } from "shared/store";

// Composition root: the only place that builds dependencies and wires features together.
const remotes = createAppRemotes();
const store = createServerStore();

const broadcaster = createBroadcaster({
	producers: slices,
	dispatch: (player, actions) => {
		// reflex#31: a batch can arrive empty once filtered.
		if (actions.size() > 0) remotes.store.dispatch.fire(player, actions);
	},
	hydrate: (player, state) => remotes.store.hydrate.fire(player, state),
});
remotes.store.start.connect((player) => broadcaster.start(player));
store.applyMiddleware(broadcaster.middleware);

const profiles = ProfileStore.New("PlayerData", DEFAULT_SAVE);
createPlayerData({ store, profiles: RunService.IsStudio() ? profiles.Mock : profiles }).start();

const currency = createCurrency({ store, clock: os.clock });
remotes.currency.collect.connect((player) => currency.collect(tostring(player.UserId)));
Players.PlayerRemoving.Connect((player) => currency.forget(tostring(player.UserId)));
