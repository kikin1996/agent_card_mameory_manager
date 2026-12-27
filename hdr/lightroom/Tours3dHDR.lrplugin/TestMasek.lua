-- Zjisti, jake AI masky tato verze Lightroomu umi. Pracuje na VIRTUALNI KOPII vybrane fotky, original nemeni.
local LrApplication = import 'LrApplication'
local LrApplicationView = import 'LrApplicationView'
local LrDevelopController = import 'LrDevelopController'
local LrDialogs = import 'LrDialogs'
local LrTasks = import 'LrTasks'
local S = require 'Spolecne'

LrTasks.startAsyncTask(function()
	local cat = LrApplication.activeCatalog()
	local p = cat:getTargetPhoto()
	if not p then LrDialogs.message('TOURS-3D HDR', 'Vyber jednu fotku (ideálně interiér s oknem).'); return end
	S.log('==== TEST MASEK', p:getFormattedMetadata('fileName'))
	local kopie
	cat:withWriteAccessDo('TOURS-3D test masek', function() kopie = cat:createVirtualCopies('TEST masek')[1] end)
	LrTasks.sleep(1)
	kopie = kopie or cat:getTargetPhoto()
	cat:setSelectedPhotos(kopie, {})
	LrApplicationView.switchToModule('develop')
	LrTasks.sleep(3)
	-- spatny podtyp schvalne: chybova hlaska vypise vsechny povolene
	S.zkus('podtypy?', LrDevelopController.createNewMask, 'aiSelection', 'xxx')
	S.zkus('typy?', LrDevelopController.createNewMask, 'xxx')
	for _, st in ipairs({ 'subject', 'sky', 'background', 'objects', 'people', 'landscape', 'person' }) do
		local ok = S.zkus('maska ' .. st, LrDevelopController.createNewMask, 'aiSelection', st)
		LrTasks.sleep(ok and 6 or 0.3)
	end
	S.zkus('detectObjects', LrDevelopController.createNewMask, 'aiSelection', 'objects', true)
	LrTasks.sleep(8)
	local ok, m = LrTasks.pcall(LrDevelopController.getAllMasks)
	S.log('vsechny masky', S.dump(m))
	-- lokalni posuvniky: zkusit nazvy parametru
	for _, k in ipairs({ 'local_Exposure', 'local_Exposure2012', 'local_Highlights2012', 'local_Shadows2012', 'local_Saturation', 'local_Temperature', 'local_Contrast2012', 'local_Whites2012', 'local_Blacks2012', 'local_Dehaze', 'local_Texture', 'local_Clarity2012' }) do
		S.zkus('param ' .. k, LrDevelopController.getRange, k)
	end
	LrDialogs.message('TOURS-3D HDR', 'Test masek hotový. Výsledek je v log.txt, Claude si ho přečte.\nVirtuální kopii „TEST masek“ můžeš smazat.')
end)
