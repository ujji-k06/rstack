-- Runs a packed file's own Build.luau outside Studio, with stand-ins for the calls that make meshes and pictures, and prints what it
-- built as JSON. selftest.py reads that. lune run selftest.luau model.rbxm
local fs, luau, process = require("@lune/fs"), require("@lune/luau"), require("@lune/process")
local roblox, serde = require("@lune/roblox"), require("@lune/serde")
local file = roblox.deserializeModel(fs.readFile(process.args[1]))[1]
roblox.implementMethod("Instance", "WaitForChild", function(self, name)
	return assert(self:FindFirstChild(name), "no " .. name)
end)
local BASE64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local digits = {}
for i = 1, 64 do
	digits[string.byte(BASE64, i)] = i - 1
end

local function decoded(text: buffer): buffer
	local s = buffer.tostring(text)
	local out = {}
	for i = 1, #s, 4 do
		local a, b, c, d = string.byte(s, i, i + 3)
		local n = digits[a] * 262144 + digits[b] * 4096 + (digits[c] or 0) * 64 + (digits[d] or 0)
		table.insert(out, string.char(n // 65536, n // 256 % 256, n % 256))
	end
	return buffer.fromstring(string.sub(table.concat(out), 1, #s // 4 * 3 - #string.match(s, "=*$")))
end

local made = {}
local Assets = {
	CreateEditableImage = function(_, options)
		return {
			Size = options.Size,
			WritePixelsBuffer = function(self, _, size, pixels)
				assert(buffer.len(pixels) == size.X * size.Y * 4)
				self.pixels = pixels
			end,
		}
	end,
	CreateEditableMesh = function()
		local mesh = { corners = {}, normals = {}, uvs = {}, faces = {} }
		local function add(list)
			return function(_, value)
				table.insert(list, value)
				return #list
			end
		end
		mesh.AddVertex, mesh.AddNormal, mesh.AddUV = add(mesh.corners), add(mesh.normals), add(mesh.uvs)
		mesh.AddTriangle = function(_, a, b, c)
			table.insert(mesh.faces, { a, b, c })
			return #mesh.faces
		end
		mesh.SetFaceNormals, mesh.SetFaceUVs, mesh.Destroy = function() end, function() end, function() end
		return mesh
	end,
	CreateDataModelContentAsync = function(_, content)
		return "CreateContentResult.Success", content
	end,
	CreateMeshPartAsync = function(_, content)
		table.insert(made, { mesh = content })
		return made[#made]
	end,
	CreateSurfaceAppearanceAsync = function(_, maps)
		return {
			Clone = function()
				return setmetatable({}, {
					__newindex = function(_, _, part)
						part.maps = maps
					end,
				})
			end,
		}
	end,
}
local services = {
	AssetService = Assets,
	EncodingService = {
		Base64Decode = function(_, text)
			return decoded(text)
		end,
		DecompressBuffer = function(_, packed)
			return buffer.fromstring(serde.decompress("zstd", buffer.tostring(packed)))
		end,
	},
}
local environment
environment = {
	game = { GetService = function(_, name)
		return services[name]
	end },
	Enum = setmetatable({}, { __index = function(_, kind)
		return setmetatable({}, { __index = function(_, name)
			return kind .. "." .. name
		end })
	end }),
	Content = { fromObject = function(object)
		return object
	end },
	Instance = { new = function()
		return { Destroy = function() end }
	end },
	CFrame = roblox.CFrame,
	Vector3 = roblox.Vector3,
	Vector2 = roblox.Vector2,
	Color3 = roblox.Color3,
	task = { wait = function() end },
	warn = print,
	script = file.Build,
	require = function(module)
		return luau.load(module.Source, { environment = environment })()
	end,
}
assert(environment.require(file.Build)(), "it didn't build")
local parts = {}
for i, part in made do
	local low, high, area = roblox.Vector3.one * math.huge, roblox.Vector3.one * -math.huge, 0
	for _, corner in part.mesh.corners do
		low, high = low:Min(part.CFrame * corner), high:Max(part.CFrame * corner)
	end
	for _, f in part.mesh.faces do
		local a = part.mesh.corners[f[1]]
		area += (part.mesh.corners[f[2]] - a):Cross(part.mesh.corners[f[3]] - a).Magnitude / 2
	end
	local maps = {}
	for name, image in part.maps do
		local sum = 0
		for at = 0, buffer.len(image.pixels) - 4, 4 do
			sum += buffer.readu8(image.pixels, at)
		end
		maps[name] = sum / (buffer.len(image.pixels) / 4)
	end
	parts[i] = { name = part.Name, low = { low.X, low.Y, low.Z }, high = { high.X, high.Y, high.Z }, area = area, red = maps }
end
print(serde.encode("json", { name = file.Name, parts = parts }))
