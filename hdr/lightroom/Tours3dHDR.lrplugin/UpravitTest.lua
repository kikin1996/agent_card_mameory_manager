-- Uprava testovacich fotek podle Nastaveni.lua + maska oblohy, pak export do hdr/srovnani-lr/upr pro kontrolu.
local LrApplication = import 'LrApplication'
local LrApplicationView = import 'LrApplicationView'
local LrDevelopController = import 'LrDevelopController'
local LrDialogs = import 'LrDialogs'
local LrTasks = import 'LrTasks'
local S = require 'Spolecne'
LrTasks.startAsyncTask(function()
	local N = dofile(_PLUGIN.path .. '/Nastaveni.lua')
	local cat = LrApplication.activeCatalog()
	local fotky = {}
	for _, p in ipairs(cat:getAllPhotos()) do
		local n = p:getFormattedMetadata('fileName')
		if N.fotky[n] and not p:getRawMetadata('isVirtualCopy') then fotky[#fotky + 1] = { p = p, n = n, c = N.fotky[n] } end
	end
	S.log('==== UPRAVA TEST', #fotky)
	if #fotky == 0 then LrDialogs.message('TOURS-3D HDR', 'Testovací fotky jsem v katalogu nenašel.'); return end
	cat:withWriteAccessDo('TOURS-3D úprava test', function()
		for _, f in ipairs(fotky) do
			local s = {}
			for k, v in pairs(N.spolecne) do s[k] = v end
			for k, v in pairs(f.c) do if k ~= 'id' and k ~= 'obloha' then s[k] = v end end
			f.p:applyDevelopSettings(s, 'TOURS-3D ' .. f.c.id)
		end
	end, { timeout = 60 })
	-- masky: obloha u exterieru, predmety (Subject) u interieru
	local function nastavMasku(typ, hodnoty, id)
		local ok = S.zkus('maska ' .. typ .. ' ' .. id, LrDevelopController.createNewMask, 'aiSelection', typ)
		if not ok then return end
		LrTasks.sleep(7)
		for k, v in pairs(hodnoty) do
			S.zkus('set ' .. k, LrDevelopController.setValue, k, v)
			S.zkus('get ' .. k, function() return tostring(LrDevelopController.getValue(k)) end)
		end
	end
	LrApplicationView.switchToModule('develop')
	for _, f in ipairs(fotky) do
		cat:setSelectedPhotos(f.p, {}); LrTasks.sleep(3)
		S.zkus('reset masek ' .. f.c.id, LrDevelopController.resetMasking)
		LrTasks.sleep(1)
		if f.c.obloha then nastavMasku('sky', N.obloha, f.c.id)
		else
			if N.predmety then nastavMasku('subject', N.predmety, f.c.id) end
		end
	end
	LrApplicationView.switchToModule('library')
	S.log('uprava test hotovo', #fotky)
	LrDialogs.message('TOURS-3D HDR', 'Upraveno: ' .. #fotky .. ' fotek. Teď spusť 4. Export HDR pro srovnání.')
end)
