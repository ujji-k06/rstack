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
		// Features are flat folders. Other code reaches one only through its index.
		files: ["src/*/features/**"],
		rules: {
			"no-restricted-imports": [
				"error",
				{ patterns: featureBoundaries },
			],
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
