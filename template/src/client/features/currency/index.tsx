import React, { useEffect } from "@rbxts/react";
import { useSelectorCreator } from "@rbxts/react-reflex";
import { HStack, Text, springs, theme, touch, useRem, useSpring } from "client/ui";
import { selectCoins } from "shared/features/currency";

export interface CoinsProps {
	readonly userId: string;
	readonly onCollect: () => void;
}

export function Coins({ userId, onCollect }: CoinsProps) {
	const rem = useRem();
	const coins = useSelectorCreator(selectCoins, userId);
	const [scale, scaleSpring] = useSpring(1, springs.bubbly);
	const row = touch(rem(3));

	useEffect(() => {
		if (coins !== undefined) scaleSpring.impulse(4);
	}, [coins]);

	return (
		<HStack
			name="Coins"
			anchorPoint={new Vector2(0.5, 0)}
			position={new UDim2(0.5, 0, 0, rem(1))}
			size={new UDim2(1, 0, 0, row)}
			spacing={rem(0.5)}
			horizontalAlignment={Enum.HorizontalAlignment.Center}
		>
			<Text
				name="Balance"
				text={coins === undefined ? "..." : tostring(coins)}
				font={theme.font}
				textColor={theme.accent}
				textSize={rem(2)}
				size={UDim2.fromOffset(rem(6), row)}
			>
				<uiscale Scale={scale} />
				<uistroke Color={theme.surface} Thickness={math.max(1, rem(0.125))} />
			</Text>
			<textbutton
				key="Collect"
				Text="Collect"
				FontFace={theme.font}
				TextColor3={theme.text}
				TextSize={rem(1.5)}
				BackgroundColor3={theme.surface}
				Size={UDim2.fromOffset(touch(rem(8)), row)}
				Event={{ Activated: onCollect }}
			>
				<uicorner CornerRadius={new UDim(0, rem(0.75))} />
			</textbutton>
		</HStack>
	);
}
