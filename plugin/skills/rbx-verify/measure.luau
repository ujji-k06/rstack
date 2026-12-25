-- Measures the running game; returns one JSON object. See rbx-verify Measure.
local HttpService = game:GetService("HttpService")
local Stats = game:GetService("Stats")
local RunService = game:GetService("RunService")
-- Read these before LibMP loads: its download counts as received data and would hide the game's own.
local recvKBps, sendKBps = Stats.DataReceiveKbps, Stats.DataSendKbps
local LibMP = require("@rbx/LibMP")

local SECONDS = 2 -- capture length; the profiler keeps at most 256 frames anyway
local LABELS = {} -- debug.profilebegin labels to time (no * or | in them), e.g. { "currency.collect" }
local VIEWS = {} -- client only: camera viewpoints, e.g. { { 0, 40, 0, 0, 0, -100 } } (x, y, z, lookX, lookY, lookZ)

local function round(n)
	return math.floor(n * 100 + 0.5) / 100
end
local function reply(t)
	return HttpService:JSONEncode(t)
end

if not RunService:IsRunning() then
	return reply({ error = "not in Play", hint = "start Play, then send this to the Client or Server datamodel" })
end
for i, v in VIEWS do
	if #v ~= 6 or (v[1] == v[4] and v[2] == v[5] and v[3] == v[6]) then
		return reply({ error = "VIEWS[" .. i .. "] needs six numbers, and the eye must differ from the target" })
	end
end

local control = LibMP.Control
local camera = if RunService:IsClient() and #VIEWS > 0 then workspace.CurrentCamera else nil
local oldType, oldCFrame = if camera then camera.CameraType else nil, if camera then camera.CFrame else nil
local session, iter

local ok, result = pcall(function()
	-- Render cost depends on what the camera sees, so read it at each viewpoint, inside
	-- this call: Studio resets the camera once the call returns.
	local views = {}
	if RunService:IsClient() then
		local function sample(name)
			task.wait(1) -- particles and streaming need about a second to show up in the counts
			table.insert(views, {
				view = name,
				drawcalls = Stats.SceneDrawcallCount,
				triangles = Stats.SceneTriangleCount,
				shadowDrawcalls = Stats.ShadowsDrawcallCount,
				uiDrawcalls = Stats.UI2DDrawcallCount,
			})
		end
		if camera then
			camera.CameraType = Enum.CameraType.Scriptable
			for i, v in VIEWS do
				camera.CFrame = CFrame.lookAt(Vector3.new(v[1], v[2], v[3]), Vector3.new(v[4], v[5], v[6]))
				sample(i)
			end
			camera.CameraType, camera.CFrame = oldType, oldCFrame
		else
			sample("current")
		end
	end

	-- Capture at the starting camera. A heavy frame can overflow the profiler's default
	-- buffer and record nothing; SetMemTargetMB isn't in Roblox's LibMP docs, so it's optional.
	control:SetFrameLimit(256)
	pcall(function()
		control:SetMemTargetMB(256)
	end)
	control:EnableProfiler(true)
	control:EnableCapture(true)
	task.wait(SECONDS)
	local snapshot = control:CaptureToBufferSync()
	local heartbeatMs = round(Stats.HeartbeatTimeMs)
	control:EnableCapture(false)

	session = LibMP.Session.OpenFromBuffer(snapshot)
	local first, last = session:GetFrameIdMin(), session:GetFrameIdMax()
	if last == 0 or session:GetFrameDesc(first) == nil then
		return {
			error = "the MicroProfiler captured no frames",
			hint = "run LibMP.Control:ShowUI(true) in its own execute_luau call, then ShowUI(false), and measure again",
			views = views,
		}
	end
	local tickToMs = session:FetchGlobalDesc().TickToMsCpu
	local frameCount = last - first + 1
	local frameTotal = 0
	for id = first, last do
		local frame = session:GetFrameDesc(id)
		frameTotal += (frame:TickEndCpu() - frame:TickStartCpu()) * tickToMs
	end

	-- Time inside the scheduler jobs that run scripts and physics, and inside each label.
	-- Labels from game scripts keep their name; labels from execute_luau code get a "::"
	-- prefix. FindTimerId returns 0 when nothing matches. Scope time is approximate: a
	-- scope cut by the start of the capture is skipped, and a label nested in itself counts twice.
	local function findTimer(name)
		for _, candidate in { name, "::" .. name } do
			local id = session:FindTimerId(candidate, true)
			if id and id > 0 then
				return id
			end
		end
		return nil
	end
	local tracked = { heartbeat = "Heartbeat(Heartbeat;Game)", simulation = "Simulation(Simulation;Game)" }
	for _, label in LABELS do
		tracked[label] = label
	end
	local byTimer, timerIds, spent, calls, missing = {}, {}, {}, {}, {}
	for key, name in tracked do
		local id = findTimer(name)
		if id then
			byTimer[id] = key
			table.insert(timerIds, id)
			spent[key], calls[key] = 0, 0
		else
			table.insert(missing, key)
		end
	end

	-- Walk only those timers, yielding now and then so Studio stays responsive.
	if #timerIds > 0 then
		iter = session:CreateLogIterator()
		iter:Configure({ TimerIds = timerIds, SkipEvents = true, SkipGpuThreads = true })
		iter:RewindTo(first, last)
		local state = iter:GetState()
		local steps = 0
		while iter:Step() do
			if state:IsExit() and not state:ThreadStackIsUnderflowed() then
				local key = byTimer[state:TimerId()]
				local scope = key and iter:GetCurrentThreadStackElement(state:ThreadStackDepth())
				if scope then
					spent[key] += (state:Timestamp() - scope:EnterTimestamp()) * tickToMs
					calls[key] += 1
				end
			end
			steps += 1
			if steps % 20000 == 0 then
				task.wait()
			end
		end
	end

	local gpuCounter = session:FindCounterId("**/frame_stats/basic/gpu_device_time_microsec")
	local gpuSample = gpuCounter and gpuCounter >= 0 and session:FetchLastCounterSample(gpuCounter)

	local function perFrame(key)
		return if spent[key] then round(spent[key] / frameCount) else "not found"
	end
	local scopes = {}
	for _, label in LABELS do
		scopes[label] = if spent[label] then { msPerFrame = perFrame(label), callsPerFrame = round(calls[label] / frameCount) } else "not found"
	end
	return {
		realm = if RunService:IsClient() then "Client" else "Server",
		views = views,
		capture = {
			camera = if RunService:IsClient() then "starting camera, after the views" else nil,
			frames = frameCount,
			frameMs = round(frameTotal / frameCount),
			jobsMs = { heartbeat = perFrame("heartbeat"), simulation = perFrame("simulation") },
			gpuMsLastFrame = if gpuSample then round(gpuSample.Value / 1000) else "unavailable",
			heartbeatMs = heartbeatMs,
			recvKBps = round(recvKBps),
			sendKBps = round(sendKBps),
			scopes = scopes,
			notFound = missing,
		},
	}
end)

-- Always leave Studio as we found it: camera back, profiler off, LibMP objects freed.
if camera then
	camera.CameraType, camera.CFrame = oldType, oldCFrame
end
pcall(function()
	control:EnableCapture(false)
	control:EnableProfiler(false)
end)
if iter then
	iter:Dispose()
end
if session then
	session:Dispose()
end
return reply(if ok then result else { error = tostring(result) })
