local LrTasks = import 'LrTasks'
local LrDialogs = import 'LrDialogs'
local S = require 'Spolecne'
LrTasks.startAsyncTask(function()
	S.zkus('auto (menu)', dofile(_PLUGIN.path .. '/Auto.lua'))
	LrDialogs.message('TOURS-3D HDR', 'Hotovo: import, HDR, úprava a export.')
end)
