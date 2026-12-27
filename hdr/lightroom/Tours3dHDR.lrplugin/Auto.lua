-- Bendl: import TIFF HDR, uprava, AI maska, export
local LrApplication = import 'LrApplication'
local LrApplicationView = import 'LrApplicationView'
local LrDevelopController = import 'LrDevelopController'
local LrExportSession = import 'LrExportSession'
local LrFileUtils = import 'LrFileUtils'
local LrTasks = import 'LrTasks'
local S = require 'Spolecne'
return function()
	local N = dofile(_PLUGIN.path .. '/Nastaveni.lua')
	local cat = LrApplication.activeCatalog()
	local jen = {}
	for _, n in ipairs(N.soubory) do jen[n] = true end
	local function najdi()
		local r = {}
		for _, p in ipairs(cat:getAllPhotos()) do if not p:getRawMetadata('isVirtualCopy') then local n = p:getFormattedMetadata('fileName'); if jen[n] then r[n] = p end end end
		return r
	end
	S.log('==== BENDL start', cat:getPath())
	local r = najdi()
	cat:withWriteAccessDo('Bendl import', function() for _, n in ipairs(N.soubory) do if not r[n] then cat:addPhoto(N.slozka .. '/' .. n) end end end, { timeout = 120 })
	r = najdi()
	local ph = {}
	for _, n in ipairs(N.soubory) do if r[n] then ph[#ph + 1] = r[n] else S.log('chybi', n) end end
	cat:withWriteAccessDo('Bendl uprava', function() for _, p in ipairs(ph) do p:applyDevelopSettings(N.spolecne, 'Bendl') end end, { timeout = 60 })
	S.log('uprava', #ph)
	if N.maska and #ph > 0 then
		LrApplicationView.switchToModule('develop'); LrTasks.sleep(3)
		for _, p in ipairs(ph) do
			cat:setSelectedPhotos(p, {}); LrTasks.sleep(5)
			S.zkus('reset', LrDevelopController.resetMasking); LrTasks.sleep(1)
			if S.zkus('maska ' .. p:getFormattedMetadata('fileName'), LrDevelopController.createNewMask, 'aiSelection', N.maska.typ) then
				LrTasks.sleep(10)
				for k, v in pairs(N.maska.hodnoty) do S.zkus('set ' .. k, LrDevelopController.setValue, k, v) end
				LrTasks.sleep(2)
				local ok, m = LrTasks.pcall(LrDevelopController.getAllMasks); S.log('masky', S.dump(m))
			end
		end
		LrApplicationView.switchToModule('library'); LrTasks.sleep(3)
	end
	LrFileUtils.createAllDirectories(N.cil)
	local ses = LrExportSession({ photosToExport = ph, exportSettings = {
		LR_export_destinationType = 'specificFolder', LR_export_destinationPathPrefix = N.cil, LR_export_useSubfolder = false,
		LR_collisionHandling = 'overwrite', LR_format = 'JPEG', LR_jpeg_quality = 0.95, LR_export_colorSpace = 'sRGB',
		LR_size_doConstrain = false, LR_reimportExportedPhoto = false, LR_minimizeEmbeddedMetadata = true, LR_outputSharpeningOn = false, LR_renamingTokensOn = false } })
	local n = 0
	for _, x in ses:renditions() do local ok, e = x:waitForRender(); if ok then n = n + 1 else S.log('export chyba', e) end end
	S.log('==== BENDL hotovo', n)
end
