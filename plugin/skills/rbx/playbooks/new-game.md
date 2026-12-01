# Playbook: new game

1. Take the pitch from the request or the design doc. If there is neither, ask for the pitch in one question and wait; everything else has a default, except the doc question in step 3.
2. Run `rstack-new ~/Projects/Roblox/<kebab-name>`, then `cd` into it in a shell call of its own and work there. It refuses a folder that already exists.
3. If the game has a design doc or an architecture doc, convert each to Markdown in `docs/` (`mkdir -p docs && uvx --from 'markitdown[docx]' markitdown <file> -o docs/design.md`; a PDF needs `markitdown[pdf]`). Ask the user which sections may go in the repo and wait, since workers send what they grep to their model provider; business plans and pricing usually stay out. Cut the rest and commit, so workers can grep the docs. Where a doc settles something the canon also covers (a library, the data layout, what the server decides), follow the doc and record each such choice under Decisions.
4. Fill GAME.md: the pitch, the core loop, and the first three features (the smallest loop that is fun to repeat). With a design doc, put `Design: docs/<file>.md` under the pitch, list every feature in the doc's build order with the section it comes from, and add the doc's own invariants (a match that settles exactly once, a ledger that must balance) to the testing policy in CLAUDE.md. Record the name and any choice you made for the user under Decisions.
5. Prove the template works on this machine before changing it: rbx-verify Launch, Doctor, Evidence and Drive, unchanged. A failure here is an environment problem; fix it first.
6. Decide what happens to the `currency` reference feature and record it under Decisions:
   - **Reshape** (the usual case when the game has one currency): build it as feature 1 with `feature.md`, renaming the three `currency` folders, the spec and the save field.
   - **Delete**, only once another per-player slice exists (`src/server/data/index.ts` needs one to load saves into): remove its slice from `shared/store`, its field from `shared/save.ts` and `selectPlayerSave`, its event in `net.zap`, its wiring in both roots and `app.tsx`, and its spec.
   - **Keep**: nothing to do.
7. Build the first three features with `feature.md`, one at a time, verifying and committing each before starting the next.
8. Send the whole game to the `rstack:rbx-reviewer` agent and fix its critical items. Anything left open goes under Unverified or Decisions in GAME.md.

**Reply:** the game's path; the pitch line; the docs under `docs/`, if any; for each feature, one line with its Jest verdict (`pass`, test count) and its playtest assert; the device sizes checked; every line still under Unverified and Gaps; the next feature you would build and why.
