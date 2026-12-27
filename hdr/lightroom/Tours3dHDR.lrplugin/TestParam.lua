-- Zjisti nazvy lokalnich posuvniku masek. Pracuje na vybrane fotce v Develop (idealne na virtualni kopii "TEST masek").
local LrApplicationView = import 'LrApplicationView'
local LrDevelopController = import 'LrDevelopController'
local LrDialogs = import 'LrDialogs'
local LrTasks = import 'LrTasks'
local S = require 'Spolecne'

LrTasks.startAsyncTask(function()
	LrApplicationView.switchToModule('develop')
	LrTasks.sleep(2)
	S.log('==== TEST POSUVNIKU')
	S.zkus('nova maska sky', LrDevelopController.createNewMask, 'aiSelection', 'sky')
	LrTasks.sleep(6)
	S.zkus('vybrana maska', function() return S.dump(LrDevelopController.getSelectedMask()) end)
	for _, k in ipairs({ 'local_Exposure', 'local_Exposure2012', 'local_Highlights2012', 'local_Shadows2012', 'local_Saturation', 'local_Temperature', 'local_Tint', 'local_Contrast2012', 'local_Whites2012', 'local_Blacks2012', 'local_Dehaze', 'local_Texture', 'local_Clarity2012' }) do
		S.zkus('range ' .. k, function() local a, b = LrDevelopController.getRange(k); return tostring(a) .. '..' .. tostring(b) end)
		S.zkus('get ' .. k, function() return tostring(LrDevelopController.getValue(k)) end)
	end
	S.zkus('set local_Exposure2012 -0.3', LrDevelopController.setValue, 'local_Exposure2012', -0.3)
	S.zkus('get po set', function() return tostring(LrDevelopController.getValue('local_Exposure2012')) end)
	S.zkus('set local_Exposure -0.3', LrDevelopController.setValue, 'local_Exposure', -0.3)
	S.zkus('get po set', function() return tostring(LrDevelopController.getValue('local_Exposure')) end)
	LrDialogs.message('TOURS-3D HDR', 'Test posuvníků hotový. Napiš Claudovi „hotovo“.')
end)
