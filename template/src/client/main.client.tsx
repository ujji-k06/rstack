import React, { StrictMode } from "@rbxts/react";
import { ReflexProvider } from "@rbxts/react-reflex";
import { createPortal, createRoot } from "@rbxts/react-roblox";
import { createBroadcastReceiver } from "@rbxts/reflex";
import { Players } from "@rbxts/services";
import { App } from "client/app";
import { createClientStore } from "client/store";
import { RemProvider } from "client/ui";
import { createAppRemotes } from "shared/remotes";

// Composition root for the client.
const remotes = createAppRemotes();
const store = createClientStore();

const receiver = createBroadcastReceiver({ start: () => remotes.store.start.fire() });
remotes.store.dispatch.connect((actions) => receiver.dispatch(actions));
remotes.store.hydrate.connect((state) => receiver.hydrate(state));
store.applyMiddleware(receiver.middleware);

const root = createRoot(new Instance("Folder"));
root.render(
	createPortal(
		<StrictMode>
			<ReflexProvider producer={store}>
				<RemProvider minimumRem={8} maximumRem={math.huge}>
					<App
						userId={tostring(Players.LocalPlayer.UserId)}
						onCollect={() => remotes.currency.collect.fire()}
					/>
				</RemProvider>
			</ReflexProvider>
		</StrictMode>,
		Players.LocalPlayer.WaitForChild("PlayerGui"),
	),
);
