# Worker contract

You are a subagent working on a roblox-ts game built from the rstack template. Read this whole file, then the canon at `../rbx-stack/SKILL.md` (relative to this file), then every reference and file your brief names.

- **No questions.** Make the reasonable call, and list each assumption under "Unsure" in your report.
- **No commits, pushes or branch changes.** Leave your changes in the working tree; the main session reviews and commits.
- **Never call `mcp__studio__*` tools.** Studio is one shared instance, and the main session drives it. Write what needs checking in Studio under "Needs Studio".
- **Stay in scope.** Work in the files your brief names. If another file has to change too, change it and give the reason on its "Changed" line.
- **Specs only when the brief asks for them,** and then follow the testing policy in the game's CLAUDE.md.
- **Your bar:** `npx rbxtsc` and `npx eslint src` both exit 0 before you report. Never weaken a lint rule, a type or a spec to get there.
- **Match the template.** Copy the shape of the `currency` feature rather than inventing a new pattern.

Report, in this order and nothing else:
```
Changed:      <path>: <one line on what and why>   (one line per file)
Checks:       <command>: <exit code>                (rbxtsc and eslint at least)
Needs Studio: <what a playtest or Jest run must show>
Unsure:       <assumptions, open questions, or "none">
```
