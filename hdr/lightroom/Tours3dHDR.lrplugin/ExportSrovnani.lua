-- Export HDR (bez -HDR-2 duplikatu) jako JPG 2400 px do hdr/srovnani-lr/lr pro srovnani. Nic v katalogu nemeni.
local LrApplication = import 'LrApplication'
local LrDialogs = import 'LrDialogs'
local LrExportSession = import 'LrExportSession'
local LrPathUtils = import 'LrPathUtils'
local LrFileUtils = import 'LrFileUtils'
local LrTasks = import 'LrTasks'
local S = require 'Spolecne'
LrTasks.startAsyncTask(function()
	local N = dofile(_PLUGIN.path .. '/Nastaveni.lua')   -- jen testovaci fotky
	local cat = LrApplication.activeCatalog()
	local fotky = {}
	for _, p in ipairs(cat:getAllPhotos()) do
		local n = p:getFormattedMetadata('fileName') or ''
		if N.fotky[n] and not p:getRawMetadata('isVirtualCopy') then fotky[#fotky + 1] = p end
	end
	local cil = N.cil or '/Users/kristiankaras/Documents/AI projekty/AI agents/AI card memory manager/hdr/srovnani-lr/upr'
	LrFileUtils.createAllDirectories(cil)
	S.log('export srovnani', #fotky, cil)
	local ses = LrExportSession({ photosToExport = fotky, exportSettings = {
		LR_export_destinationType = 'specificFolder', LR_export_destinationPathPrefix = cil, LR_export_useSubfolder = false,
		LR_collisionHandling = 'overwrite', LR_format = 'JPEG', LR_jpeg_quality = N.velikost and 0.85 or 0.95, LR_export_colorSpace = 'sRGB',
		LR_size_doConstrain = N.velikost ~= nil, LR_size_resizeType = 'longEdge', LR_size_maxHeight = N.velikost or 2400, LR_size_maxWidth = N.velikost or 2400, LR_size_units = 'pixels',
		LR_size_doNotEnlarge = true, LR_reimportExportedPhoto = false, LR_minimizeEmbeddedMetadata = true,
		LR_outputSharpeningOn = false, LR_renamingTokensOn = false } })
	local n = 0
	for _, r in ses:renditions() do local ok, e = r:waitForRender(); if ok then n = n + 1 else S.log('export chyba', e) end end
	S.log('export hotovo', n)
	LrDialogs.message('TOURS-3D HDR', 'Export pro srovnání hotový: ' .. n .. ' z ' .. #fotky .. ' fotek.')
end)
