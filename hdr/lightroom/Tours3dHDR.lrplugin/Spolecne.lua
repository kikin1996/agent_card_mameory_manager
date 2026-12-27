-- spolecne funkce: log do souboru vedle pluginu, cekani, bezpecne volani
local LrTasks = import 'LrTasks'
local LrPathUtils = import 'LrPathUtils'
local M = {}
M.LOG = LrPathUtils.child(_PLUGIN.path, 'log.txt')
function M.log(...)
	local t = {}
	for i = 1, select('#', ...) do t[#t + 1] = tostring(select(i, ...)) end
	local f = io.open(M.LOG, 'a')
	if f then f:write(os.date('%H:%M:%S '), table.concat(t, ' '), '\n'); f:close() end
end
function M.zkus(nazev, fn, ...)
	local ok, r = LrTasks.pcall(fn, ...)
	M.log(nazev, ok and 'OK' or 'CHYBA', tostring(r))
	return ok, r
end
-- jednoduchy zapis tabulky do textu (pro log)
function M.dump(v, d)
	d = d or 0
	if type(v) ~= 'table' or d > 4 then return tostring(v) end
	local s = {}
	for k, x in pairs(v) do s[#s + 1] = tostring(k) .. '=' .. M.dump(x, d + 1) end
	return '{' .. table.concat(s, ', ') .. '}'
end
return M
