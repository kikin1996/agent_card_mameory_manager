-- Nastaveni testovacich fotek. Kolo 4 (kontrast, cerne, vyhled z oken). Kolo 3 (kolo 2 + struktura, svetla, drevo, koupelna, exterier zvlast). Kolo 2: styl podle externi firmy (mereni 10 paru LR vs. firma).
-- Firma: silne zesvetlene stiny, svetle tony srovnane na ~81, bila do tepleho kremu (b ~ +1.5),
-- drevo +50 % sytost, zelen +80 %, modry nadech od oken pryc, mikrokontrast ~1.4x.
-- Pravidla: bez agresivniho HDR, bez vyhlazovani, nic prepaleneho, jednotny styl.
local SPOLECNE = {
	LensProfileEnable = 1, AutoLateralCA = 1, PerspectiveUpright = 3,
	Exposure2012 = 0.15, Contrast2012 = 8, Highlights2012 = -70, Shadows2012 = 10, Whites2012 = -15, Blacks2012 = -28,
	ToneCurveName2012 = 'Custom', ToneCurvePV2012 = { 0, 6, 21, 61, 42, 100, 75, 143, 111, 172, 150, 188, 190, 204, 226, 224, 255, 250 },
	-- kolo 4: firma ma hlubsi cerne, ~1.5x vic lokalniho kontrastu a o ~4 svetlejsi stredni tony
	Texture = 30, Clarity2012 = 28, Dehaze = 4, Vibrance = 0, Saturation = 0,
	Sharpness = 70, SharpenDetail = 35, SharpenRadius = 1.0, SharpenEdgeMasking = 15,
	-- barvy: drevo oranzovejsi a sytejsi, zelen mene nez v kole 2, modry nadech pryc
	SaturationAdjustmentOrange = 45, HueAdjustmentOrange = -4, SaturationAdjustmentYellow = 8, SaturationAdjustmentGreen = 15,
	SaturationAdjustmentAqua = -20, SaturationAdjustmentBlue = -35,
}
local F = {
	-- Uherske Hradiste (zalohy Nastaveni-brno.lua, Nastaveni-veseli.lua)
	['P2016078-HDR.dng'] = { id = 'uh-078', Temperature = 4000, Tint = 29, Exposure2012 = 0.0, SaturationAdjustmentOrange = 10 },
	['P2016099-HDR.dng'] = { id = 'uh-099', Temperature = 4000, Tint = 14, Exposure2012 = 0.55, SaturationAdjustmentOrange = 20 },
	['P2016169-HDR.dng'] = { id = 'uh-169', Temperature = 3470, Tint = 8, Exposure2012 = 0.22, SaturationAdjustmentOrange = 20 },
}
-- maska predmetu (AI Subject: umyvadlo, vana, nabytek): o kus svetlejsi a s vic kresbou nez okoli, jako u firmy
local PREDMETY = { local_Exposure = 0.25, local_Whites2012 = 10, local_Shadows2012 = 15, local_Texture = 10 }
-- vyhled z oken (AI Landscape: budovy a zelen za oknem): ztmavit a dodat kresbu, aby okno nebylo bila plocha
local VYHLED = { local_Exposure = -0.7, local_Highlights2012 = -60, local_Dehaze = 20, local_Contrast2012 = 15, local_Saturation = 10 }
-- maska oblohy: lokalni posuvniky maji rozsah -100..100 (expozice v EV)
local OBLOHA = { local_Exposure = -0.4, local_Highlights2012 = -40, local_Saturation = 35, local_Temperature = -25, local_Dehaze = 15 }
local CIL = '/Users/kristiankaras/Desktop/2026-Plocha/12/Fornusek Uherské Hradiště byt/fotky-upravene/lightroom'
return { cil = CIL, velikost = nil, spolecne = SPOLECNE, fotky = F, obloha = OBLOHA, predmety = PREDMETY, vyhled = VYHLED }
