@GAME.md

Built with rstack: start work with `/rstack:rbx`. The `rbx-stack` skill holds the conventions.

Testing policy:
- Write specs only for what a playtest can't see: reducers and selectors, economy maths, save migrations, purchase idempotency, remote validators, and the broadcaster's privacy filter.
- Each feature gets one spec file against its public API, usually 3 to 8 cases. A bug fix adds exactly one case.
- Break-it check for every new case: break the behaviour it guards, paste the red Studio JSON, restore the code, paste the green JSON, then commit once.
- Fake only the injected boundaries (profile store, clock, random). Specs use the real store and selectors; lint bans mocks, skips and snapshots.
- Change an assertion only when the requirement changed, and say so before the edit.
