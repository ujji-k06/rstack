-- Network events. Run `zap` after editing: it regenerates src/server/net.luau and
-- src/client/net.luau with their .d.ts files. .claude/verify runs it too.
opt server_output = "src/server/net.luau"
opt client_output = "src/client/net.luau"
opt typescript = true
opt casing = "camelCase"

-- Client events are SingleSync. One packet can carry thousands of copies of an
-- event, and a sync callback costs a plain call per copy where an async one spawns
-- a thread, so their handlers must never yield or error, and drop repeats first.

-- Reflex sync: the client asks once, then the server sends state and actions.
-- Only server events may carry unknown, because Zap passes it through unchecked.
event storeStart = {
	from: Client,
	type: Reliable,
	call: SingleSync,
}

event storeDispatch = {
	from: Server,
	type: Reliable,
	call: SingleAsync,
	data: unknown, -- BroadcastAction[]
}

event storeHydrate = {
	from: Server,
	type: Reliable,
	call: SingleAsync,
	data: unknown, -- SharedState
}

-- An intent, not a value: the server decides how much to grant.
event currencyCollect = {
	from: Client,
	type: Reliable,
	call: SingleSync,
}
