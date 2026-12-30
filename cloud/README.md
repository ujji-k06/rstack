# rstack games in a Claude Code Project

A [Project](https://code.claude.com/docs/en/claude-projects) is one conversation that starts a cloud session, called a thread, for each task. Every thread gets a machine of its own with 4 CPUs and 16 GB of memory. The Claude plan covers the machines, and all the threads draw on its usage limits. They bake textures slowly: `rbx-model`'s example took 8.5 minutes on one, against about a minute on a 16-thread laptop.

## Set it up

1. At [claude.ai/customize/plugins](https://claude.ai/customize/plugins), choose Add, then Add marketplace, and enter `ujji-k06/rstack`. Add the rstack plugin from it and turn on Sync automatically. Threads load the plugins on your claude.ai account, and can't see the ones on your computer.
2. At [claude.ai/code](https://claude.ai/code), open the environment selector under the message box and choose New environment. Call it `rstack` and paste `setup.sh` into Setup script. Under Network access, choose Limited, keep Allow package managers ticked and add `download.blender.org` to Allowed domains.
3. Install the [Claude GitHub App](https://github.com/apps/claude) on each game's repository. Only the owner of a repository can do that. A GitHub organisation can do it once for all of its repositories.
4. Under Projects, make a project and add the games' repositories. In its settings, pick the `rstack` environment, set the coordinator to Opus and the threads to Sonnet, and paste in the instructions below.
5. On the computer that has Studio, run this in the game's folder and leave it running. It takes one thread at a time, because there is one Studio, and gives each thread a worktree so that your own files stay as they are.

   ```sh
   claude remote-control --spawn worktree --capacity 1 --no-create-session-in-dir
   ```

A project belongs to one person. Teammates each make their own from these steps, and the work meets in pull requests.

## Project instructions

```text
This project builds our Roblox games and their 3D models. Each game is a roblox-ts repository made with rstack, and the rstack plugin holds the playbooks.

Starting a thread
- Use one thread for each feature, fix or model, and run three at most. When there are many alike, finish one first, its last review included, then run the rest in batches of three, never at max effort. If I ask for more at once, say what it would cost and wait for my answer. Give it the game's repository and the spec or issue it works from.
- If the game's repository isn't attached, add it. Run npm ci, then read its CLAUDE.md and GAME.md. If either is missing, say so and stop.
- For game code, load rstack's rbx skill and follow its playbook. For a model, load rbx-model.
- Threads run on Sonnet. Ask me before you start one on Opus.

Working
- Branch from main, commit as you go, push, and open one draft pull request. Don't push to main, merge, force-push or upload anything to Roblox.
- Do what the task asks and nothing else. If something you need is missing, say exactly what and stop. Put other ideas in your report.
- Run .claude/verify yourself before you call work done, and paste its result.

Cloud threads
- A frozen thread shows no error. While any run, check every 30 minutes when each was last active and whether its branch moved on GitHub. Switching to another Claude account loses every thread, so ask me first.
- The tools are already installed. rokit install fails, because GitHub's API refuses repositories the session doesn't hold.
- ds and studio-up aren't there. Use your own subagents.
- Baking is slow there. Ask me before a bake that would take over half an hour, because my computer may be the better place for it.
- There is no Studio, so never report a Studio check as done. List what a playtest must show under "Needs Studio" in the pull request.

Studio
- Studio checks run on my computer through Remote Control, one thread at a time. When a pull request is ready, propose a thread there that checks out its branch in the thread's own worktree, runs npm ci and rbx-verify, and posts the result on the pull request. The worktree has no place file, so open the one in the game's main folder.

Writing
- In code, commits and pull requests, don't name people, quote conversations or mention an AI.
```
