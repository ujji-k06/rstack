import { config, type SpringOptions } from "@rbxts/react-ripple";
import { GuiService } from "@rbxts/services";

// The only file that imports @rbxts-ui, so a kit swap touches one place.
export { HStack, Layer, VStack } from "@rbxts-ui/layout";
export { Frame, Text } from "@rbxts-ui/primitives";
export { RemProvider, useRem } from "@rbxts-ui/rem";
export { useSpring } from "@rbxts/react-ripple";

export const theme = {
	surface: Color3.fromRGB(24, 24, 27),
	text: Color3.fromRGB(250, 250, 250),
	accent: Color3.fromRGB(255, 196, 0),
	font: new Font("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold),
};

/** Phones shrink rem below a comfortable tap size, so floor every tappable dimension at 44 px (Apple HIG). */
export const touch = (px: number) => math.max(px, 44);

const presets = {
	gentle: config.gentle,
	responsive: { tension: 400 } as SpringOptions,
	bubbly: { tension: 400, friction: 14 } as SpringOptions,
};
const instant: SpringOptions = { dampingRatio: 1, frequency: 10 };

/** Spring presets. With reduced motion on, every preset settles fast without overshoot. */
export const springs: typeof presets = GuiService.ReducedMotionEnabled
	? { gentle: instant, responsive: instant, bubbly: instant }
	: presets;
