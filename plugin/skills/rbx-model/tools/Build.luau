--!native
--!optimize 2
-- Builds the model on its stand from the data that pack.py put in this file, so it needs no uploaded assets.
local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local INFO = require(script.Info)
-- A picture that nothing holds is collected, and its map turns white.
local held = {}

local function read(name: string): buffer
	local folder = script.Data:WaitForChild(name)
	local pieces = table.create(INFO.pieces[name])
	for i = 1, INFO.pieces[name] do
		pieces[i] = folder:WaitForChild(tostring(i)).Value
	end
	local packed = EncodingService:Base64Decode(buffer.fromstring(table.concat(pieces)))
	return EncodingService:DecompressBuffer(packed, Enum.CompressionAlgorithm.Zstd)
end

-- Each plane holds the step from the pixel on its left. Colours keep red and blue as their distance from green, with a fourth
-- plane for how solid they are when the look is clear in places. Normals drop Z, and the rest have one plane.
local function picture(look: number, map: string, tile: number): EditableImage
	local from, px = read(string.format("%s_%d_%d", map, look, tile)), INFO.looks[look].sizes[map]
	local clear = INFO.looks[look].clear
	local n = px * px
	local to = buffer.create(n * 4)
	local u8, w32 = buffer.readu8, buffer.writeu32
	for y = 0, px - 1 do
		local a, b, c, d = 0, 0, 0, if clear then 0 else 255
		for i = y * px, y * px + px - 1 do
			a = (a + u8(from, i)) % 256
			if map == "ColorMap" then
				b = (b + u8(from, n + i)) % 256
				c = (c + u8(from, 2 * n + i)) % 256
				if clear then
					d = (d + u8(from, 3 * n + i)) % 256
				end
				w32(to, i * 4, d * 0x1000000 + (c + b) % 256 * 65536 + b * 256 + (a + b) % 256)
			elseif map == "NormalMap" then
				b = (b + u8(from, n + i)) % 256
				local nx, ny = a / 127.5 - 1, b / 127.5 - 1
				local nz = math.sqrt(math.max(0, 1 - nx * nx - ny * ny))
				w32(to, i * 4, 0xFF000000 + math.round((nz + 1) * 127.5) * 65536 + b * 256 + a)
			else
				w32(to, i * 4, 0xFF000000 + a * 65793)
			end
		end
	end
	local image = AssetService:CreateEditableImage({ Size = Vector2.new(px, px) })
	assert(image, "Studio has no memory left for the pictures")
	image:WritePixelsBuffer(Vector2.zero, image.Size, to)
	table.insert(held, image)
	return image
end

-- Every column is 16 bit steps, all the low bytes and then all the high ones.
local function mesh(index: number, name: string, part): MeshPart
	local from, at = read(string.format("Mesh_%d_%d", index, part.tile)), 0
	local function column(n: number): { number }
		local out, sum = table.create(n), 0
		for i = 0, n - 1 do
			sum = (sum + buffer.readu8(from, at + i) + buffer.readu8(from, at + n + i) * 256) % 65536
			out[i + 1] = sum
		end
		at += n * 2
		return out
	end
	local px, py, pz = column(part.corners), column(part.corners), column(part.corners)
	local ox, oy = column(part.corners), column(part.corners)
	local us, vs = column(part.corners), column(part.corners)
	local fa, fb, fc = column(part.faces), column(part.faces), column(part.faces)
	local m = AssetService:CreateEditableMesh()
	assert(m, "Studio has no memory left for the meshes")
	local v, n, t = table.create(part.corners), table.create(part.corners), table.create(part.corners)
	for i = 1, part.corners do
		v[i] = m:AddVertex(Vector3.new(px[i], py[i], pz[i]) / INFO.grid - part.size / 2)
		-- Normals are folded onto an octahedron.
		local x, y = ox[i] / 2047.5 - 1, oy[i] / 2047.5 - 1
		local z = 1 - math.abs(x) - math.abs(y)
		if z < 0 then
			x, y = (1 - math.abs(y)) * (if x < 0 then -1 else 1), (1 - math.abs(x)) * (if y < 0 then -1 else 1)
		end
		n[i] = m:AddNormal(Vector3.new(x, y, z).Unit)
		t[i] = m:AddUV(Vector2.new(us[i], vs[i]) / 65535)
	end
	for i = 1, part.faces do
		local a, b, c = fa[i] + 1, fb[i] + 1, fc[i] + 1
		local face = m:AddTriangle(v[a], v[b], v[c])
		m:SetFaceNormals(face, { n[a], n[b], n[c] })
		m:SetFaceUVs(face, { t[a], t[b], t[c] })
	end
	-- The finished mesh is kept in its fixed form, which takes far less memory.
	local result, fixed = AssetService:CreateDataModelContentAsync(Content.fromObject(m))
	local done = result == Enum.CreateContentResult.Success
	local made = AssetService:CreateMeshPartAsync(if done then fixed else Content.fromObject(m), {
		CollisionFidelity = Enum.CollisionFidelity.Box,
		RenderFidelity = Enum.RenderFidelity.Precise,
	})
	if done then
		m:Destroy()
	else
		table.insert(held, m)
	end
	made.Name = name
	made.Anchored = true
	made.CanCollide = false
	made.Material = Enum.Material.SmoothPlastic
	made.Color = Color3.new(1, 1, 1)
	made.PivotOffset = CFrame.new(-part.middle)
	return made
end

return function()
	local file = script.Parent
	local stand = file:WaitForChild("Stand")
	local label = stand:WaitForChild("Sign"):WaitForChild("Label")
	label.Text = "Loading " .. INFO.name .. "..."
	local old = file:FindFirstChild("Built")
	if old then
		old:Destroy()
	end
	task.wait()
	local built = Instance.new("Model")
	built.Name = "Built"
	-- What is built here can't be saved, so it stays out of the file.
	built.Archivable = false
	local ok, problem = pcall(function()
		local looks = {}
		for i, look in INFO.looks do
			looks[i] = {}
			for tile = 1, look.tiles do
				local maps = {}
				for map in look.sizes do
					maps[map] = Content.fromObject(picture(i, map, tile))
				end
				looks[i][tile] = AssetService:CreateSurfaceAppearanceAsync(maps)
				looks[i][tile].AlphaMode = if look.clear then Enum.AlphaMode.Transparency else Enum.AlphaMode.Overlay
				task.wait()
			end
		end
		for i, part in INFO.parts do
			-- Each part is a model of up to four meshes, one for each tile of its sheet, and turns about its own origin.
			local whole = Instance.new("Model")
			whole.Name = part.name
			for _, piece in part.tiles do
				local made = mesh(i, part.name, piece)
				made.CFrame = stand.CFrame * INFO.ground * part.frame * CFrame.new(piece.middle)
				looks[part.look][piece.tile]:Clone().Parent = made
				made.Parent = whole
				task.wait()
			end
			whole.WorldPivot = stand.CFrame * INFO.ground * part.frame
			whole.Parent = built
		end
	end)
	if ok then
		built.Parent = file
		label.Text = ""
	else
		built:Destroy()
		label.Text = INFO.name .. " couldn't load: " .. tostring(problem)
		warn(label.Text)
	end
	return ok
end
