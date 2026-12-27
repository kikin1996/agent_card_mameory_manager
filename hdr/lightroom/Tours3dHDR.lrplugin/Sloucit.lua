-- HDR slouceni samotnym Lightroomem: pro kazdou serii ji vybere a zmackne Ctrl+Shift+H (Sloucit HDR bez dialogu,
-- s poslednim pouzitym nastavenim). Proto nejdriv jednou rucne: Fotografie > Sloucit fotografie > HDR
-- (Automaticky zarovnat, Automaticke nastaveni, Odstraneni duchu: Stredni, Vytvorit stoh) > Sloucit.
local LrApplication = import 'LrApplication'
local LrApplicationView = import 'LrApplicationView'
local LrDialogs = import 'LrDialogs'
local LrFileUtils = import 'LrFileUtils'
local LrPathUtils = import 'LrPathUtils'
local LrTasks = import 'LrTasks'
local LrProgressScope = import 'LrProgressScope'
local S = require 'Spolecne'
local SADY = require 'Sady'

local function hdrCesta(f) return LrPathUtils.removeExtension(f) .. '-HDR.dng' end
-- hledani podle nazvu souboru (findPhotoByPath selhava na diakritice v ceste: NFC vs NFD)
local function rejstrik(cat)
	local r = {}
	for _, p in ipairs(cat:getAllPhotos()) do
		if not p:getRawMetadata('isVirtualCopy') then r[p:getFormattedMetadata('fileName')] = p end
	end
	return r
end
local function najdi(cat, f, r)
	return cat:findPhotoByPath(f) or (r or rejstrik(cat))[LrPathUtils.leafName(f)]
end

LrTasks.startAsyncTask(function()
	local cat = LrApplication.activeCatalog()
	if 'ok' ~= LrDialogs.confirm('TOURS-3D HDR', 'Sloučím ' .. #SADY .. ' sérií do HDR (Ctrl+Shift+H).\n\nNejdřív jednou ručně slouč jakoukoli sérii přes Fotografie > Sloučit fotografie > HDR s nastavením: Automaticky zarovnat, Automatické nastavení, Odstranění duchů Střední, Vytvořit stoh.\n\nLightroom se nebude přepínat dopředu, můžeš mezitím pracovat v jiné aplikaci. Jen v Lightroomu během slučování nic neklikej.', 'Sloučit', 'Zrušit') then return end
	local sbirka
	cat:withWriteAccessDo('TOURS-3D sbirka HDR', function() sbirka = cat:createCollection('Brno Byt 1 – HDR', nil, true) end)
	LrApplicationView.switchToModule('library'); LrApplicationView.gridView()
	local pr = LrProgressScope({ title = 'TOURS-3D: HDR slučování' })
	local hotovo, chyby = 0, {}
	for i, s in ipairs(SADY) do
		if pr:isCanceled() then break end
		pr:setPortionComplete(i - 1, #SADY); pr:setCaption(s.id)
		local cil = hdrCesta(s.soubory[1])
		local r = rejstrik(cat)
		local h = najdi(cat, cil, r)
		if not h then
			local ph = {}
			for _, f in ipairs(s.soubory) do ph[#ph + 1] = najdi(cat, f, r) end
			if #ph ~= #s.soubory then chyby[#chyby + 1] = s.id .. ' (není importováno)' else
			cat:setSelectedPhotos(ph[1], ph); LrTasks.sleep(1.5)
			local skript = LrPathUtils.child(_PLUGIN.path, 'sloucit_pozadi.applescript')
			local rc
			for pokus = 1, 3 do   -- menu Photo existuje jen v Library/Develop: vratit se do mrizky a zkusit znovu
				LrApplicationView.switchToModule('library'); LrApplicationView.gridView()
				cat:setSelectedPhotos(ph[1], ph); LrTasks.sleep(1.5)
				rc = LrTasks.execute('osascript "' .. skript .. '" >> "' .. S.LOG .. '" 2>&1')
				S.log('osascript', s.id, 'pokus', pokus, rc)
				if rc == 0 then break end
				LrTasks.sleep(3)
			end
			for _ = 1, (rc == 0 and 240 or 0) do   -- az 4 minuty na serii
				LrTasks.sleep(1); h = najdi(cat, cil)
				if h then break end
			end
			end
		end
		if not h and not (chyby[#chyby] or ""):find(s.id, 1, true) then chyby[#chyby + 1] = s.id; S.log('HDR CHYBA', s.id) end
		if h then
			cat:withWriteAccessDo('TOURS-3D HDR ' .. s.id, function()
				sbirka:addPhotos({ h }); h:addKeyword(cat:createKeyword(s.id, {}, false, nil, true)); h:addKeyword(cat:createKeyword('HDR', {}, false, nil, true))
			end, { timeout = 30 })
			hotovo = hotovo + 1; S.log('HDR', s.id, cil)
		end
	end
	pr:done()
	LrDialogs.message('TOURS-3D HDR', 'Sloučeno: ' .. hotovo .. ' z ' .. #SADY .. (#chyby > 0 and ('\nNepovedlo se: ' .. table.concat(chyby, ', ')) or '') .. '\nSbírka „Brno Byt 1 – HDR“.')
end)
