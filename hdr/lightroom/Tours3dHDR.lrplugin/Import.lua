-- Importuje RAW serie Bytu 1 do katalogu (soubory zustavaji, kde jsou), kazdou serii jako stoh, s klicovym slovem id serie.
local LrApplication = import 'LrApplication'
local LrDialogs = import 'LrDialogs'
local LrFileUtils = import 'LrFileUtils'
local LrTasks = import 'LrTasks'
local LrProgressScope = import 'LrProgressScope'
local S = require 'Spolecne'
local SADY = require 'Sady'

LrTasks.startAsyncTask(function()
	local cat = LrApplication.activeCatalog()
	local chybi = {}
	for _, s in ipairs(SADY) do
		for _, f in ipairs(s.soubory) do if not LrFileUtils.exists(f) then chybi[#chybi + 1] = f end end
	end
	if #chybi > 0 then
		LrDialogs.message('TOURS-3D HDR', #chybi .. ' souborů ještě není v počítači (stahují se z Drive). Zkus to za chvíli.\nPrvní chybějící: ' .. chybi[1]); return
	end
	local pr = LrProgressScope({ title = 'TOURS-3D: import sérií' })
	local n = 0
	for i, s in ipairs(SADY) do
		if pr:isCanceled() then break end
		pr:setPortionComplete(i - 1, #SADY); pr:setCaption(s.id)
		cat:withWriteAccessDo('TOURS-3D import ' .. s.id, function()
			local sbirka = cat:createCollection('Brno Byt 1 – série', nil, true)
			local kw = cat:createKeyword(s.id, {}, false, nil, true)
			local prvni
			for j, f in ipairs(s.soubory) do
				local p = cat:findPhotoByPath(f)
				if not p then
					if prvni then p = cat:addPhoto(f, prvni, 'below') else p = cat:addPhoto(f) end
					n = n + 1
				end
				prvni = prvni or p
				p:addKeyword(kw); sbirka:addPhotos({ p })
			end
		end, { timeout = 60 })
	end
	pr:done()
	S.log('import hotovo, novych fotek', n)
	LrDialogs.message('TOURS-3D HDR', 'Import hotový: ' .. #SADY .. ' sérií, nově přidáno ' .. n .. ' fotek.\nSbírka „Brno Byt 1 – série“.')
end)
