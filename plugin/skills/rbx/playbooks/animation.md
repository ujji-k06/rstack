# Playbook: animation

For how a character, creature, vehicle or prop moves, or a motion that looks stiff or floaty. A screen's motion is `ui.md`, and smoke, sparks and light are `vfx.md`.

1. **Write the job down** in one sentence: who moves, what the player should read from it, and what it comes from and goes into. Then list the rig, whether it loops, how long it may take, the camera that shows it, and every moment that the game, a sound or an effect waits for, such as the frame a foot lands.
2. **Choose how to make it**, taking the first that will do:
   - code, for a door, a wheel, recoil or a head that follows something: a tween or a spring, an `IKControl`, or a turn multiplied into a joint's `Transform` in `PreSimulation`
   - an animation that exists: one of Roblox's, one that the game's owner owns, or one that is granted to the game
   - keys of your own, written in code or posed in Blender
   - the user, in Studio's Animation Editor, or in a video that the Studio MCP's `generate_animation_from_video` turns into a `KeyframeSequence`. That sends the video to Roblox, so ask first
   - the Studio MCP's `generate_animation`, for one R15 character with no props and no fingers. Each try leaves a new asset on the account for good, so ask before every one

   An R15 avatar's joints are `AnimationConstraint`s, in every game from 18 February 2027, so don't look for a `Motor6D` or write to `C0` and `C1`.
3. **Agree the target.** Ask which clip or game it should move like, unless the user has said. Step through it frame by frame and write down, in seconds, the wind-up, the contact, the follow-through and the settle. Show the user the main poses as pictures and wait for their answer. Keep other people's footage out of the repo.
4. **Block it in.** Set only the main poses at those times, and look at them from the game's camera. Get the timing right before you add keys between them. Let the hips lead and the arms and head follow, keep planted feet still, and end a loop on the keys it starts with. Keys in a `KeyframeSequence` play in Studio without an upload, through the temporary id that `AnimationClipProvider:RegisterAnimationClip` returns.
5. **Get the user's yes on it in motion.** Do rbx-verify Launch, then Drive steps 1 and 2. Play it in the game, record it with the Studio MCP's `video_capture`, and read the video as sheets of about six numbered frames beside the target. Fix what's off. Then show the user a short video, at game speed and slowed down, because stills can't settle how it moves.
6. **Upload it and wire it in**, once they say yes to the upload too. Upload it as the user or group that owns the game, or it won't play there. Open the file in Studio first: one that Studio didn't write may not upload or play, and a place built by Rojo doesn't prove that it will. Load it once through the `Animator` and keep the track. Set its priority (`Idle`, then `Movement`, then `Action` up to `Action4`) and its fades. Take step 1's moments from markers, with `GetMarkerReachedSignal`, for what players see and hear. The server decides every outcome by itself. Then run `.claude/verify`, send the change to the `rstack:rbx-reviewer` agent and fix its critical items.
7. **Try to break it** with rbx-verify Drive: interrupt it, start it twice, walk and turn during it, die and respawn, and watch it from a second player's screen. Finish with the console gate. Put what Studio couldn't show under Unverified in GAME.md, update the feature's line, and commit.

**Reply:** the sentence from step 1; how it was made, and why that way; the target with its times; the sheets beside the target; its id, priority and markers; what step 7 tried; the user's verdict; the lines added under Unverified.
