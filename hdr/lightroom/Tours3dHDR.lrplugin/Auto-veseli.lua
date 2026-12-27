-- Automaticky beh bez klikani: import serie ze Sady.lua, HDR slouceni, uprava podle Nastaveni.lua (bez masek, obloha se meni po exportu), export plne velikosti.
local LrApplication = import 'LrApplication'
local LrApplicationView = import 'LrApplicationView'
local LrExportSession = import 'LrExportSession'
local LrFileUtils = import 'LrFileUtils'
local LrPathUtils = import 'LrPathUtils'
local LrTasks = import 'LrTasks'
local S = require 'Spolecne'
return function()
	local SADY = dofile(_PLUGIN.path .. '/Sady.lua')
	local N = dofile(_PLUGIN.path .. '/Nastaveni.lua')
	local cat = LrApplication.activeCatalog()
	local function rejstrik()
		local r = {}
		for _, p in ipairs(cat:getAllPhotos()) do if not p:getRawMetadata('isVirtualCopy') then r[p:getFormattedMetadata('fileName')] = p end end
		return r
	end
	S.log('==== AUTO start', #SADY)
	-- 1. import
	for _, s in ipairs(SADY) do
		local r = rejstrik()
		cat:withWriteAccessDo('TOURS-3D auto import ' .. s.id, function()
			local prvni
			for _, f in ipairs(s.soubory) do
				local p = r[LrPathUtils.leafName(f)]
				if not p then p = prvni and cat:addPhoto(f, prvni, 'below') or cat:addPhoto(f) end
				prvni = prvni or p
			end
		end, { timeout = 120 })
		S.log('auto import', s.id)
	end
	-- 2. HDR
	local hotove = {}
	for _, s in ipairs(SADY) do
		local cil = LrPathUtils.leafName(LrPathUtils.removeExtension(s.soubory[1]) .. '-HDR.dng')
		local h = rejstrik()[cil]
		if not h then
			local r = rejstrik(); local ph = {}
			for _, f in ipairs(s.soubory) do ph[#ph + 1] = r[LrPathUtils.leafName(f)] end
			local skript = LrPathUtils.child(_PLUGIN.path, 'sloucit_pozadi.applescript')
			for pokus = 1, 3 do
				LrApplicationView.switchToModule('library'); LrApplicationView.gridView()
				cat:setSelectedPhotos(ph[1], ph); LrTasks.sleep(2)
				local rc = LrTasks.execute('osascript "' .. skript .. '" >> "' .. S.LOG .. '" 2>&1')
				S.log('auto merge', s.id, 'pokus', pokus, rc)
				for _ = 1, 300 do LrTasks.sleep(1); h = rejstrik()[cil]; if h then break end end
				if h then break end
			end
		end
		S.log('auto HDR', s.id, h and 'OK' or 'CHYBA')
		if h then hotove[#hotove + 1] = { p = h, n = cil } end
	end
	-- 3. uprava
	cat:withWriteAccessDo('TOURS-3D auto uprava', function()
		for _, f in ipairs(hotove) do
			local c = N.fotky[f.n] or {}
			local s = {}
			for k, v in pairs(N.spolecne) do s[k] = v end
			for k, v in pairs(c) do if k ~= 'id' and k ~= 'obloha' then s[k] = v end end
			f.p:applyDevelopSettings(s, 'TOURS-3D ' .. (c.id or f.n))
		end
	end, { timeout = 60 })
	S.log('auto uprava', #hotove)
	-- 4. export
	local fotky = {}
	for _, f in ipairs(hotove) do fotky[#fotky + 1] = f.p end
	LrFileUtils.createAllDirectories(N.cil)
	local ses = LrExportSession({ photosToExport = fotky, exportSettings = {
		LR_export_destinationType = 'specificFolder', LR_export_destinationPathPrefix = N.cil, LR_export_useSubfolder = false,
		LR_collisionHandling = 'overwrite', LR_format = 'JPEG', LR_jpeg_quality = 0.95, LR_export_colorSpace = 'sRGB',
		LR_size_doConstrain = false, LR_reimportExportedPhoto = false, LR_minimizeEmbeddedMetadata = true,
		LR_outputSharpeningOn = false, LR_renamingTokensOn = false } })
	local n = 0
	for _, r in ses:renditions() do local ok, e = r:waitForRender(); if ok then n = n + 1 else S.log('auto export chyba', e) end end
	S.log('==== AUTO hotovo export', n)
end
