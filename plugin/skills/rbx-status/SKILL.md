---
name: rbx-status
description: Reports where an rstack game stands from its files and git, covering what was built lately, what other branches or sessions have in progress, what is queued next, and which decisions are open and who owns them. Use when the user asks where development is, what's next, what changed, or what needs deciding in a roblox-ts game built with rstack.
---

# rbx-status

Read-only. Answer from the files and git as they are now, since another session may have moved both on from anything you remember or a summary says.

1. GAME.md is usually in context already through CLAUDE.md's import; read it only if it isn't. Read just the parts of other docs you need: the backlog GAME.md points to for what's queued, and the decisions file for questions still open.
2. In one shell call from the game folder, run `git status --short`, `git worktree list`, `git branch --sort=-committerdate`, `git log --all --oneline --since="3 days ago"` and, when the branch has an upstream, `git log --oneline @{u}..` for unpushed commits. If the game's CLAUDE.md names a second repo, such as `git private`, check its status too. A branch, worktree or uncommitted change you didn't make is another session's work in progress: report it as that, never as merged or done.
3. Reply in this order, briefly unless the user asks for everything:
   - Built lately: one line per item, newest first, naming its spec or commit.
   - In progress elsewhere: each branch, worktree or set of uncommitted changes, and what it holds.
   - Next: the queue in order, with what each item waits for.
   - Open decisions: numbered and grouped by owner, one line each with what it blocks. Leave out deferred questions that block nothing unless the user asks for everything.
   - Can't be checked yet: only what the next step depends on, with what each check needs, such as a device or a published place.
4. Use the game's own names for people, phases and features, and propose no new work unless asked.
