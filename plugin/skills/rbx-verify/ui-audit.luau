-- Audits the player's UI as it is on screen now; returns one JSON object. Send it
-- alone in one execute_luau call on the Client datamodel during Play, once per device.
local HttpService = game:GetService("HttpService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local Stats = game:GetService("Stats")
local UserInputService = game:GetService("UserInputService")

local LAYERS = {} -- ScreenGui names to audit; empty means every ScreenGui except Roblox's TouchGui
local SELECT = {} -- containers to test gamepad selection on, e.g. { "Menus.Shop" } (paths under PlayerGui)
local LIMIT = 10 -- most offenders listed per check

task.wait(1) -- let a device switch, layout and opening springs settle
local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
local viewport = workspace.CurrentCamera.ViewportSize
local inset = GuiService:GetGuiInset()
local topbar = GuiService.TopbarInset
local phone = math.min(viewport.X, viewport.Y) < 500 -- tap and text minimums apply to phones only

-- AbsolutePosition is measured from below the top bar; screen coordinates aren't.
local function screenRect(gui)
	local p = gui.AbsolutePosition + inset
	return p.X, p.Y, p.X + gui.AbsoluteSize.X, p.Y + gui.AbsoluteSize.Y
end
local function overlaps(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2)
	return ax1 < bx2 and bx1 < ax2 and ay1 < by2 and by1 < ay2
end
local function shown(gui)
	local node = gui
	while node and node:IsA("GuiObject") do
		if not node.Visible then
			return false
		end
		node = node.Parent
	end
	return true
end
local function luminance(c)
	local function channel(v)
		return if v <= 0.03928 then v / 12.92 else ((v + 0.055) / 1.055) ^ 2.4
	end
	return 0.2126 * channel(c.R) + 0.7152 * channel(c.G) + 0.0722 * channel(c.B)
end
local function contrast(a, b)
	local la, lb = luminance(a), luminance(b)
	return (math.max(la, lb) + 0.05) / (math.min(la, lb) + 0.05)
end

-- Roblox's own touch controls, if this screen has them. The thumbstick zone (where a
-- drag starts the thumbstick) only matters to HUD layers: menus above it take the input.
local avoid = {}
local touchGui = playerGui:FindFirstChild("TouchGui")
if touchGui then
	for _, name in { "JumpButton", "ThumbstickStart", "DynamicThumbstickFrame", "ThumbstickFrame" } do
		local control = touchGui:FindFirstChild(name, true)
		if control and shown(control) then
			local x1, y1, x2, y2 = screenRect(control)
			table.insert(avoid, { name, x1, y1, x2, y2, hudOnly = name:find("Frame") ~= nil })
		end
	end
end
-- Text inherits size from UIScale ancestors, but TextSize doesn't show it.
local function scaleOf(gui)
	local scale, node = 1, gui
	while node and node:IsA("GuiBase2d") do
		local s = node:FindFirstChildWhichIsA("UIScale")
		if s then
			scale *= s.Scale
		end
		node = node.Parent
	end
	return scale
end

local problems = { smallTarget = {}, smallText = {}, textScaled = {}, offscreen = {}, lowContrast = {}, textOverWorld = {}, underTopbar = {}, overTouchControls = {}, notSelectable = {} }
local total = 0
local function report(kind, gui, detail)
	local list = problems[kind]
	total += 1
	if #list < LIMIT then
		table.insert(list, gui:GetFullName():gsub("^.-PlayerGui%.", "") .. (if detail then " " .. detail else ""))
	end
end

-- The colour text is read against: its own background, or the nearest opaque frame behind it.
local function backing(gui)
	local node = gui
	while node and node:IsA("GuiObject") do
		if node.BackgroundTransparency < 0.5 then
			return node.BackgroundColor3
		end
		node = node.Parent
	end
	return nil
end
local function outlined(gui)
	local stroke = gui:FindFirstChildWhichIsA("UIStroke")
	return stroke ~= nil and stroke.Enabled and stroke.Transparency < 0.5
end

local smallest = nil
for _, layer in playerGui:GetChildren() do
	local wanted = if #LAYERS > 0 then table.find(LAYERS, layer.Name) ~= nil else layer.Name ~= "TouchGui"
	if not (layer:IsA("ScreenGui") and layer.Enabled and wanted) then
		continue
	end
	local hud = layer.DisplayOrder < 10 -- the Layers convention: HUD below 10, menus and up from 10
	for _, gui in layer:GetDescendants() do
		if not gui:IsA("GuiObject") or not shown(gui) then
			continue
		end
		-- Rows inside a scrolling list may sit outside the screen until scrolled to, so
		-- only placement checks are skipped for them.
		local scrolled = gui:FindFirstAncestorWhichIsA("ScrollingFrame") ~= nil
		local x1, y1, x2, y2 = screenRect(gui)
		local size = gui.AbsoluteSize
		if not scrolled and (x1 < -1 or y1 < -1 or x2 > viewport.X + 1 or y2 > viewport.Y + 1) then
			report("offscreen", gui, string.format("(%d,%d to %d,%d)", x1, y1, x2, y2))
		end
		if gui:IsA("TextLabel") or gui:IsA("TextButton") or gui:IsA("TextBox") then
			if gui.TextScaled then
				report("textScaled", gui)
			elseif phone and gui.Text ~= "" and gui.TextSize * scaleOf(gui) < 11 then
				report("smallText", gui, string.format("%.0f px", gui.TextSize * scaleOf(gui)))
			end
			if gui.Text ~= "" and gui.TextTransparency < 0.5 then
				local behind = backing(gui)
				if behind then
					local ratio = contrast(gui.TextColor3, behind)
					if ratio < (if gui.TextSize >= 24 then 3 else 4.5) then
						report("lowContrast", gui, string.format("%.1f:1", ratio))
					end
				elseif not outlined(gui) then
					-- Over the 3D world the backdrop changes, so it needs an outline or a backing panel.
					report("textOverWorld", gui)
				end
			end
		end
		if gui:IsA("GuiButton") then
			if not smallest or math.min(size.X, size.Y) < math.min(smallest[2].X, smallest[2].Y) then
				smallest = { gui, size }
			end
			if phone and (size.X < 44 or size.Y < 44) then
				report("smallTarget", gui, string.format("%dx%d", size.X, size.Y))
			end
			if not gui.Selectable then
				report("notSelectable", gui)
			end
			if not scrolled then
				-- Roblox's buttons fill the top bar outside TopbarInset, on the left and maybe the right.
				if overlaps(x1, y1, x2, y2, 0, 0, topbar.Min.X, topbar.Height) or overlaps(x1, y1, x2, y2, topbar.Max.X, 0, viewport.X, topbar.Height) then
					report("underTopbar", gui)
				end
				for _, zone in avoid do
					if (hud or not zone.hudOnly) and overlaps(x1, y1, x2, y2, zone[2], zone[3], zone[4], zone[5]) then
						report("overTouchControls", gui, zone[1])
					end
				end
			end
		end
	end
end

local selection = {}
for _, path in SELECT do
	local node = playerGui
	for part in string.gmatch(path, "[^%.]+") do
		node = node and node:FindFirstChild(part)
	end
	if node then
		local previous = GuiService.SelectedObject
		GuiService:Select(node)
		local picked = GuiService.SelectedObject
		selection[path] = {
			picked = if picked then picked:GetFullName():gsub("^.-PlayerGui%.", "") else "nothing selectable",
			inside = picked ~= nil and picked:IsDescendantOf(node),
		}
		GuiService.SelectedObject = previous
	else
		selection[path] = "not found"
	end
end

return HttpService:JSONEncode({
	viewport = string.format("%dx%d", viewport.X, viewport.Y),
	preferredInput = tostring(UserInputService.PreferredInput),
	uiDrawcalls = Stats.UI2DDrawcallCount,
	smallestTarget = if smallest then string.format("%s %dx%d", smallest[1].Name, smallest[2].X, smallest[2].Y) else nil,
	problemCount = total,
	problems = problems,
	selection = selection,
})
