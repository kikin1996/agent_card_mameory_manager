-- Zakladni uprava HDR fotky ve stylu TOURS-3D + AI masky pojmenovane podle casti mistnosti, aby se daly rucne doladit.
-- Verze 0.1: masky a hodnoty se upresni podle vysledku testu masek (log.txt).
local LrApplication = import 'LrApplication'
local LrApplicationView = import 'LrApplicationView'
local LrDevelopController = import 'LrDevelopController'
local LrDialogs = import 'LrDialogs'
local LrTasks = import 'LrTasks'
local LrProgressScope = import 'LrProgressScope'
local S = require 'Spolecne'

-- globalni uprava (svetly, cisty interier; okna citelna; nic prepaleneho)
local ZAKLAD = {
	LensProfileEnable = 1, AutoLateralCA = 1, PerspectiveUpright = 3,   -- korekce objektivu, svislice
	Highlights2012 = -70, Shadows2012 = 45, Whites2012 = 15, Blacks2012 = -12,
	Texture = 8, Clarity2012 = 4, Dehaze = 4, Vibrance = 18, Saturation = 4,
}
-- masky: { podtyp, lokalni upravy }
local MASKY = {
	{ 'sky', { local_Exposure = -0.3, local_Saturation = 0.2, local_Dehaze = 0.15 } },   -- obloha / vyhled
	{ 'objects', {} },   -- predmety a nabytek: bez zmeny, pripravene na rucni upravu
}

local function nastav(k, v)
	-- lokalni parametry maji v ruznych verzich ruzne nazvy, zkusit obe
	local ok = LrTasks.pcall(LrDevelopController.setValue, k, v)
	if not ok then ok = LrTasks.pcall(LrDevelopController.setValue, k .. '2012', v) end
	S.log('  ', k, v, ok and 'ok' or 'nejde')
end

LrTasks.startAsyncTask(function()
	local cat = LrApplication.activeCatalog()
	local fotky = cat:getTargetPhotos()
	if #fotky == 0 then LrDialogs.message('TOURS-3D HDR', 'Vyber HDR fotky (sbírka „Brno Byt 1 – HDR“).'); return end
	local pr = LrProgressScope({ title = 'TOURS-3D: úprava + masky' })
	cat:withWriteAccessDo('TOURS-3D zaklad', function()
		for _, p in ipairs(fotky) do p:applyDevelopSettings(ZAKLAD, 'TOURS-3D základ') end
	end, { timeout = 60 })
	LrApplicationView.switchToModule('develop')
	for i, p in ipairs(fotky) do
		if pr:isCanceled() then break end
		pr:setPortionComplete(i - 1, #fotky); pr:setCaption(p:getFormattedMetadata('fileName'))
		cat:setSelectedPhotos(p, {}); LrTasks.sleep(2.5)
		S.log('== uprava', p:getFormattedMetadata('fileName'))
		for _, m in ipairs(MASKY) do
			local ok = S.zkus('maska ' .. m[1], LrDevelopController.createNewMask, 'aiSelection', m[1])
			if ok then
				LrTasks.sleep(6)
				for k, v in pairs(m[2]) do nastav(k, v) end
			end
		end
	end
	pr:done()
	LrDialogs.message('TOURS-3D HDR', 'Hotovo: ' .. #fotky .. ' fotek. Masky najdeš v panelu Maskování a můžeš je dál upravovat.')
end)
