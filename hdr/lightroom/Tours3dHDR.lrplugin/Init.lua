-- Po startu Lightroomu hlida soubor prikaz.txt v plug-inu; obsah "auto" spusti Auto.lua (bez klikani).
local LrTasks = import 'LrTasks'
local LrFileUtils = import 'LrFileUtils'
local S = require 'Spolecne'
LrTasks.startAsyncTask(function()
	local f = _PLUGIN.path .. '/prikaz.txt'
	S.log('init: hlidam prikaz.txt')
	while true do
		if LrFileUtils.exists(f) then
			local h = io.open(f); local p = h and h:read('*l') or ''; if h then h:close() end
			LrFileUtils.delete(f)
			S.log('prikaz', p)
			if p == 'auto' then S.zkus('auto', dofile(_PLUGIN.path .. '/Auto.lua')) end
		end
		LrTasks.sleep(2)
	end
end)
