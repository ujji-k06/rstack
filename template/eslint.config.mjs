// ESLint 10 flat config: the roblox-ts rule sets, plus feature boundaries and rules that stop faked tests.
import js from "@eslint/js";
import tsPlugin from "@typescript-eslint/eslint-plugin";
import tsParser from "@typescript-eslint/parser";
import jestPlugin from "eslint-plugin-jest";
import robloxTs from "eslint-plugin-roblox-ts";
import prettierRecommended from "eslint-plugin-prettier/recommended";

const featureBoundaries = [
	{ group: ["../*"], message: "Leave a feature through an absolute path to another feature's index." },
	{ group: ["*/features/*/*"], message: "Import the feature's index, not its internals." },
];
// pretty-react-hooks 0.7.0's binding hooks read React internals that @rbxts/react 17.3.13 changed. Given a plain
// binding they crash the whole UI on mount, and only a Play run shows it.
const bindingHooks = {
	name: "@rbxts/pretty-react-hooks",
	importNames: ["useBindingState", "useBindingListener"],
	message:
		"They crash on mount under @rbxts/react 17.3.13: derive values with binding.map or joinBindings, and keep ones that change rarely in useState.",
};
const selectorHooks = {
	name: "@rbxts/react-reflex",
	importNames: ["useSelector", "useSelectorCreator"],
	message: "In 0.3.7 they can leave an old value on screen: import both from client/store.",
};
const clientPaths = [bindingHooks, selectorHooks];

export default [
	// zap generates src/*/net.d.ts from net.zap.
	{ ignores: ["out/", "include/", "src/*/net.d.ts"] },
	js.configs.recommended,
	...tsPlugin.configs["flat/recommended"],
	{ plugins: { "roblox-ts": robloxTs }, ...robloxTs.configs.recommended },
	prettierRecommended,
	{
		files: ["**/*.ts", "**/*.tsx"],
		languageOptions: {
			parser: tsParser,
			sourceType: "module",
			parserOptions: {
				ecmaFeatures: { jsx: true },
				tsconfigRootDir: import.meta.dirname,
			},
		},
		rules: { "prettier/prettier": "warn" },
	},
	{
		files: ["src/client/**"],
		rules: { "no-restricted-imports": ["error", { paths: clientPaths }] },
	},
	{
		// Features are flat folders. Other code reaches one only through its index. The paths repeat the block above,
		// because this block's setting replaces it.
		files: ["src/*/features/**"],
		rules: {
			"no-restricted-imports": ["error", { paths: clientPaths, patterns: featureBoundaries }],
		},
	},
	{
		files: ["src/**/*.spec.ts"],
		plugins: { jest: jestPlugin },
		settings: { jest: { globalPackage: "@rbxts/jest-globals", version: 27 } },
		linterOptions: { noInlineConfig: true },
		rules: {
			"jest/expect-expect": "error",
			"jest/no-conditional-expect": "error",
			"jest/no-disabled-tests": "error",
			"jest/no-focused-tests": "error",
			"jest/no-standalone-expect": "error",
			"jest/no-restricted-matchers": [
				"error",
				{
					toMatchSnapshot: "No snapshots.",
					toMatchInlineSnapshot: "No snapshots.",
					toThrowErrorMatchingSnapshot: "No snapshots.",
					toThrowErrorMatchingInlineSnapshot: "No snapshots.",
				},
			],
			// Repeats the feature boundaries, because this block's setting replaces the one above.
			"no-restricted-imports": [
				"error",
				{
					paths: [
						{
							name: "@rbxts/jest-globals",
							importNames: ["jest"],
							message: "No mocks or spies: inject a plain fake (a clock, a stub store) instead.",
						},
					],
					patterns: featureBoundaries,
				},
			],
			"no-restricted-properties": [
				"error",
				{ object: "jest", property: "mock", message: "Fake only injected dependencies." },
				{ object: "it", property: "todo", message: "Write the case or leave it out." },
				{ object: "test", property: "todo", message: "Write the case or leave it out." },
			],
		},
	},
];
