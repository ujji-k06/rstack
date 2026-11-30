# Playbook: new game

1. Take the pitch from the request. If there is none, ask for it in one question and wait; everything else has a default.
2. Run `rstack-new ~/Projects/Roblox/<kebab-name>` and work in that directory. It refuses a folder that already exists.
3. Fill GAME.md: the pitch, the core loop, and the first three features (the smallest loop that is fun to repeat). Record the name and any choice you made for the user under Decisions.
4. Prove the template works on this machine before changing it: rbx-verify Launch, Doctor, Evidence and Drive, unchanged. A failure here is an environment problem; fix it first.
5. Decide what happens to the `currency` reference feature and record it under Decisions:
   - **Reshape** (the usual case when the game has one currency): build it as feature 1 with `feature.md`, renaming the three `currency` folders, the spec and the save field.
   - **Delete**, only once another per-player slice exists (`src/server/data/index.ts` needs one to load saves into): remove its slice from `shared/store`, its field from `shared/save.ts` and `selectPlayerSave`, its remote, its wiring in both roots and `app.tsx`, and its spec.
   - **Keep**: nothing to do.
6. Build each of the three features with `feature.md`, one at a time, verifying and committing each before starting the next.
7. Run the reviewer pass over the whole game with `../rbx-stack/references/production.md` and fix its critical items. Anything left open goes under Unverified or Decisions in GAME.md.

**Reply:** the game's path; the pitch line; for each feature, one line with its Jest verdict (`pass`, test count) and its playtest assert; the device sizes checked; every line still under Unverified and Gaps; the next feature you would build and why.
