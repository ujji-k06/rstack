// Writes test.project.json: default.project.json without the ship-only ignores, so Studio gets specs and Jest.
import { readFileSync, writeFileSync } from "node:fs";

const project = JSON.parse(readFileSync("default.project.json", "utf8"));
project.globIgnorePaths = project.globIgnorePaths.filter((glob) => !/jest|spec|node_modules/.test(glob));
writeFileSync("test.project.json", JSON.stringify(project, null, "\t") + "\n");
