# Playbook: bug fix

1. Reproduce on the real surface before reading code: a playtest through rbx-verify Drive, or a Jest run if the bug sits in a specced invariant. Paste the evidence (console lines, assert output or red JSON). A bug you can't reproduce isn't fixed yet; say what you tried.
2. Find the root cause. Grep every caller of the function you plan to change, and fix it where all of them route through.
3. If the broken behaviour is an invariant from the testing policy, add exactly one case to that feature's spec. Run it before the fix and paste the red JSON; that is this case's break-it check.
4. Fix it with the smallest change. If evidence refutes your hypothesis, revert what that hypothesis motivated before trying the next one.
5. Rerun the step 1 reproduction on the same surface. Inconclusive is not a pass.
6. Run every line of `.claude/verify` (it is a list of commands, not a script), then rbx-verify Evidence; paste the green JSON.
7. Commit, with the root cause in the message body.

**Reply:** the symptom; the root cause in one sentence; the red evidence and the green evidence from the same surface; the spec case added, or why none was; files changed.
