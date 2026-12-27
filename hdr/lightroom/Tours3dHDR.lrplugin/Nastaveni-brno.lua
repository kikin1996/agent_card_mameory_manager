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
	-- kolo 4 na vsechny fotky Bytu 1; WB z mereni zakladniho exportu (cil: bila a~0, b~+1.1)
	['DJI_20261203144319_0682_D-HDR.dng'] = { id = 'byt1-dron-02', Exposure2012 = -0.1, Highlights2012 = -100, Shadows2012 = 45, Whites2012 = -10, Blacks2012 = -10, Temperature = 5680, Tint = 7, ToneCurveName2012 = 'Linear', ToneCurvePV2012 = { 0, 0, 255, 255 }, SaturationAdjustmentYellow = 25, Texture = 22, Clarity2012 = 14, obloha = true },
	['P1034818-HDR.dng'] = { id = 'byt1-34', Exposure2012 = -0.3, Temperature = 2800, Tint = 2 },
	['P1034825-HDR.dng'] = { id = 'byt1-35', Exposure2012 = -0.3, Temperature = 2790, Tint = 3 },
	['P1034832-HDR.dng'] = { id = 'byt1-36', Exposure2012 = -0.3, Temperature = 2785, Tint = 4 },
	['P1034839-HDR.dng'] = { id = 'byt1-37', Exposure2012 = -0.18, Temperature = 2650, Tint = -1 },
	['P2004858-HDR.dng'] = { id = 'byt1-01', Exposure2012 = 0.18, Temperature = 4075, Tint = 17 },
	['P2004865-HDR.dng'] = { id = 'byt1-02', Exposure2012 = 0.17, Temperature = 4075, Tint = 17 },
	['P2004872-HDR.dng'] = { id = 'byt1-03', Exposure2012 = 0.23, Temperature = 4095, Tint = 20 },
	['P2004879-HDR.dng'] = { id = 'byt1-04', Exposure2012 = 0.13, Temperature = 4190, Tint = 19 },
	['P2004886-HDR.dng'] = { id = 'byt1-05', Exposure2012 = 0.16, Temperature = 4180, Tint = 19 },
	['P2004893-HDR.dng'] = { id = 'byt1-06', Exposure2012 = 0.15, Temperature = 4225, Tint = 19 },
	['P2004900-HDR.dng'] = { id = 'byt1-07', Exposure2012 = 0.14, Temperature = 4190, Tint = 19 },
	['P2004914-HDR.dng'] = { id = 'byt1-09', Exposure2012 = -0.1, Highlights2012 = -100, Shadows2012 = 45, Whites2012 = -10, Blacks2012 = -10, Temperature = 5250, Tint = 24,
		ToneCurveName2012 = 'Linear', ToneCurvePV2012 = { 0, 0, 255, 255 }, SaturationAdjustmentYellow = 25, Texture = 22, Clarity2012 = 14, obloha = true },
	['P2004928-HDR.dng'] = { id = 'byt1-11', Exposure2012 = 0.11, Temperature = 4085, Tint = 18 },
	['P2004949-HDR.dng'] = { id = 'byt1-13', Exposure2012 = -0.05, Temperature = 4270, Tint = 16 },
	['P2004956-HDR.dng'] = { id = 'byt1-14', Exposure2012 = -0.1, Temperature = 4475, Tint = 16 },
	['P2004970-HDR.dng'] = { id = 'byt1-16', Exposure2012 = -0.1, Temperature = 4455, Tint = 16 },
	['P2004977-HDR.dng'] = { id = 'byt1-17', Exposure2012 = 0.01, Temperature = 4660, Tint = 16 },
	['P2004984-HDR.dng'] = { id = 'byt1-18', Exposure2012 = -0.0, Temperature = 4680, Tint = 16 },
	['P2004991-HDR.dng'] = { id = 'byt1-19', Exposure2012 = -0.08, Temperature = 3805, Tint = 13 },
	['P2004998-HDR.dng'] = { id = 'byt1-20', Exposure2012 = -0.07, Temperature = 3765, Tint = 14 },
	['P2005005-HDR.dng'] = { id = 'byt1-21', Exposure2012 = -0.11, Temperature = 3840, Tint = 13 },
	['P2005012-HDR.dng'] = { id = 'byt1-22', Exposure2012 = -0.07, Temperature = 3765, Tint = 14 },
	['P2005019-HDR.dng'] = { id = 'byt1-23', Exposure2012 = -0.08, Temperature = 3765, Tint = 14 },
	['P2005033-HDR.dng'] = { id = 'byt1-25', Exposure2012 = 0.24, Temperature = 3765, Tint = 12 },
	['P2005040-HDR.dng'] = { id = 'byt1-26', Exposure2012 = 0.22, Temperature = 3840, Tint = 13 },
	['P2005047-HDR.dng'] = { id = 'byt1-27', Exposure2012 = 0.22, Temperature = 3765, Tint = 13 },
	['P2005054-HDR.dng'] = { id = 'byt1-28', Exposure2012 = 0.22, Temperature = 3765, Tint = 13 },
	['P2005061-HDR.dng'] = { id = 'byt1-29', Exposure2012 = 0.45, Temperature = 4555, Tint = 9, SaturationAdjustmentGreen = -15, SaturationAdjustmentAqua = -30 },
	['P2005075-HDR.dng'] = { id = 'byt1-31', Exposure2012 = -0.18, Temperature = 3760, Tint = 13 },
	['P2005082-HDR.dng'] = { id = 'byt1-32', Exposure2012 = -0.12, Temperature = 3690, Tint = 13 },
}
-- maska predmetu (AI Subject: umyvadlo, vana, nabytek): o kus svetlejsi a s vic kresbou nez okoli, jako u firmy
local PREDMETY = { local_Exposure = 0.25, local_Whites2012 = 10, local_Shadows2012 = 15, local_Texture = 10 }
-- vyhled z oken (AI Landscape: budovy a zelen za oknem): ztmavit a dodat kresbu, aby okno nebylo bila plocha
local VYHLED = { local_Exposure = -0.7, local_Highlights2012 = -60, local_Dehaze = 20, local_Contrast2012 = 15, local_Saturation = 10 }
-- maska oblohy: lokalni posuvniky maji rozsah -100..100 (expozice v EV)
local OBLOHA = { local_Exposure = -0.4, local_Highlights2012 = -40, local_Saturation = 35, local_Temperature = -25, local_Dehaze = 15 }
return { spolecne = SPOLECNE, fotky = F, obloha = OBLOHA, predmety = PREDMETY, vyhled = VYHLED }
