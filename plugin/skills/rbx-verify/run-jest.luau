-- Runs the project's Jest specs inside Studio and returns one JSON verdict.
-- Send it alone in an execute_luau call (datamodel "Edit"): signals die after a
-- require() in the same chunk. Set EXPECTED_STAMP below to the contents of
-- out/shared/stamp.txt first. "pass" is the only field that decides the result.
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local EXPECTED_STAMP = "__STAMP__"

local function verdict(fields)
	return HttpService:JSONEncode(fields)
end

local function readStamp()
	local shared = ReplicatedStorage:FindFirstChild("TS")
	local stampValue = shared and shared:FindFirstChild("stamp")
	return if stampValue then stampValue.Value else nil
end

-- Rojo syncs a moment after npm run test:studio, so give this build's stamp up to 10 s to arrive.
local stamp = readStamp()
local deadline = os.clock() + 10
while stamp ~= EXPECTED_STAMP and os.clock() < deadline do
	task.wait(0.1)
	stamp = readStamp()
end
if stamp ~= EXPECTED_STAMP then
	-- Jest would test the old build, so a break-it check's red run would prove nothing.
	return verdict({ pass = false, stamp = stamp, expectedStamp = EXPECTED_STAMP, error = "Studio still had an older build after 10 s" })
end

local include = ReplicatedStorage:FindFirstChild("rbxts_include")
local scope = include and include:FindFirstChild("node_modules") and include.node_modules:FindFirstChild("@rbxts-js")
local jest = scope and scope:FindFirstChild("Jest")
local root = ServerScriptService:FindFirstChild("TS")
if not jest or not root then
	return verdict({ pass = false, error = "Jest or ServerScriptService.TS missing: is rojo serving test.project.json?" })
end

-- Studio caches require() for the whole session and Jest loads jest.config with a plain
-- require, so run against a fresh copy or edits to the config are ignored.
local config = root:FindFirstChild("jest.config")
local freshConfig = config and config:Clone()
if config then
	config.Parent = nil
	freshConfig.Parent = root
end
local ok, status, result = pcall(function()
	return require(jest).runCLI(root, { ci = true, verbose = false }, { root }):awaitStatus()
end)
if config then
	freshConfig:Destroy()
	config.Parent = root
end
if not ok then
	return verdict({ pass = false, stamp = stamp, error = tostring(status) })
end
if status ~= "Resolved" then
	return verdict({ pass = false, stamp = stamp, error = tostring(result) })
end

local results = result.results
local failures = {}
for _, suite in results.testResults do
	if suite.testExecError then
		table.insert(failures, { name = suite.testFilePath, message = tostring(suite.testExecError.message) })
	end
	for _, test in suite.testResults do
		if test.status == "failed" then
			local message = table.concat(test.failureMessages, "\n")
			table.insert(failures, { name = test.fullName, message = string.sub(message, 1, 2000) })
		end
	end
end

return verdict({
	pass = stamp == EXPECTED_STAMP
		and results.numTotalTests >= 1
		and results.numFailedTests == 0
		and results.numPendingTests == 0
		and results.numTodoTests == 0
		and results.numRuntimeErrorTestSuites == 0,
	stamp = stamp,
	expectedStamp = EXPECTED_STAMP,
	numTotalTests = results.numTotalTests,
	numFailedTests = results.numFailedTests,
	numPendingTests = results.numPendingTests,
	numTodoTests = results.numTodoTests,
	numRuntimeErrorTestSuites = results.numRuntimeErrorTestSuites,
	failures = failures,
})
