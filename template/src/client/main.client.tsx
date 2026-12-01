import React, { StrictMode } from "@rbxts/react";
import { ReflexProvider } from "@rbxts/react-reflex";
import { createPortal, createRoot } from "@rbxts/react-roblox";
import { type BroadcastAction, createBroadcastReceiver } from "@rbxts/reflex";
import { Players } from "@rbxts/services";
import { App } from "client/app";
import * as net from "client/net";
import { createClientStore } from "client/store";
import { RemProvider } from "client/ui";
import type { SharedState } from "shared/store";

// Composition root for the client.
const store = createClientStore();

const receiver = createBroadcastReceiver({ start: () => net.storeStart.fire() });
// Zap types these as unknown; the server only ever sends these shapes.
net.storeDispatch.setCallback((actions) => receiver.dispatch(actions as BroadcastAction[]));
net.storeHydrate.setCallback((state) => receiver.hydrate(state as SharedState));
store.applyMiddleware(receiver.middleware);

const root = createRoot(new Instance("Folder"));
root.render(
	createPortal(
		<StrictMode>
			<ReflexProvider producer={store}>
				<RemProvider minimumRem={8} maximumRem={math.huge}>
					<App userId={tostring(Players.LocalPlayer.UserId)} onCollect={() => net.currencyCollect.fire()} />
				</RemProvider>
			</ReflexProvider>
		</StrictMode>,
		Players.LocalPlayer.WaitForChild("PlayerGui"),
	),
);
