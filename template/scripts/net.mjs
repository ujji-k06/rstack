// Runs zap, which writes shared types in a new order every time. When only that order changed, this puts the old files back,
// so a Stop with no change to net.zap leaves no diff.
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";

const files = ["src/server/net.luau", "src/server/net.d.ts", "src/client/net.luau", "src/client/net.d.ts"];
const read = (file) => (existsSync(file) ? readFileSync(file, "utf8") : "");
const blocks = (text) =>
	text
		.split(/\n+(?=[a-z])/i)
		.sort()
		.join("\n");

const before = files.map(read);
execFileSync("zap", { stdio: "inherit" });
if (files.every((file, i) => blocks(before[i]) === blocks(read(file)))) {
	files.forEach((file, i) => writeFileSync(file, before[i]));
}
