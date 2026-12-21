# Principles

One line each, plus what enforces it. Cite them by name in your reply when one shaped a decision.

1. **Server decides, client asks.** Client events carry intents, never outcomes. Enforced by the intent-only events in `net.zap` and by review.
2. **Terse state, derived views.** Store the minimum and derive the rest with selectors. Enforced by review, and by specs on selectors that carry rules.
3. **Features meet at their index.** A feature imports another only through its `index`, and only the composition roots wire features together. Enforced by ESLint `no-restricted-imports`.
4. **Inject what varies.** Store, clock, random and profile store come in as dependencies, and those are the only things a spec fakes. Enforced by the lint ban on `jest.mock`.
5. **Prove it on the real surface.** Stamp-matched Studio JSON, or a playtest assert after a server round trip. Inconclusive is not a pass. Enforced by rbx-verify and the Stop hook.
6. **Few tests, each guarding an invariant a playtest can't see.** Watch each new case fail once with the break-it check. Enforced by the testing policy and its lint rules.
7. **Lessons become lint, types or specs before prose.** If a mistake can recur, make the toolchain catch it. Enforced by review.
8. **Phone first.** rem sizing, 44 px touch targets, safe areas and gamepad selection. Enforced by `touch()` and the rbx-verify device screenshots.
9. **Smallest change that works.** Delete before adding, and reuse before writing. Enforced by review.
10. **Write it down, briefly.** GAME.md holds the pitch, the features, unverified checks and decisions. Every session and every worker reads it, so it aims for under 30 KB, with older Decisions in `docs/decisions.md`. Enforced by the router's second and sixth steps.
