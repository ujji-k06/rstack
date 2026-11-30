import React from "@rbxts/react";
import { Coins } from "client/features/currency";
import { Layer } from "client/ui";

export interface AppProps {
	readonly userId: string;
	readonly onCollect: () => void;
}

/** One root. Menus, modals and toasts become more Layers with a higher displayOrder. */
export function App({ userId, onCollect }: AppProps) {
	return (
		<Layer name="HUD" displayOrder={1}>
			<Coins userId={userId} onCollect={onCollect} />
		</Layer>
	);
}
