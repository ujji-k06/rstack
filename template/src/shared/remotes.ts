import { Client, Server, createRemotes, namespace, remote, throttleMiddleware } from "@rbxts/remo";
import type { BroadcastAction } from "@rbxts/reflex";
import type { SharedState } from "shared/store";

/** Call once per realm, in the composition root. */
export function createAppRemotes() {
	return createRemotes({
		store: namespace({
			start: remote<Server>().middleware(throttleMiddleware(1)),
			dispatch: remote<Client, [actions: BroadcastAction[]]>(),
			hydrate: remote<Client, [state: SharedState]>(),
		}),
		currency: namespace({
			// An intent, not a value: the server decides how much to grant.
			collect: remote<Server>().middleware(throttleMiddleware(0.5)),
		}),
	});
}

export type AppRemotes = ReturnType<typeof createAppRemotes>;
