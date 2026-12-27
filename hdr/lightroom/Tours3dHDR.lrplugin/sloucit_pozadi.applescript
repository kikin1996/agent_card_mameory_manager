-- HDR slouceni bez prepnuti na Lightroom: Photo > Photo Merge > HDR a v dialogu Merge (pres Zpristupneni)
on klikniMerge()
	tell application "System Events" to tell process "Adobe Lightroom Classic"
		repeat with w in windows
			try
				set b to (first button of w whose name is "Merge")
				if enabled of b then
					click b
					return true
				end if
			end try
		end repeat
	end tell
	return false
end klikniMerge

-- dialog muze zustat otevreny z minula: nejdriv ho dokoncit
if klikniMerge() then delay 3
tell application "System Events" to tell process "Adobe Lightroom Classic"
	set m to menu 1 of menu item "Photo Merge" of menu 1 of menu bar item "Photo" of menu bar 1
	click (first menu item of m whose name starts with "HDR")
end tell
repeat 120 times
	delay 1
	if klikniMerge() then return "ok"
end repeat
return "timeout"
