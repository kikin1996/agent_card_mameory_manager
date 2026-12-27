-- Bendl 12/2026: HDR jako float TIFF, uprava + AI maska oblohy/vyhledu
local B = '/Users/kristiankaras/Desktop/2026-Plocha/12/Bendl/Evžena Rošického – byt 2+kk/'
return {
	cil = B .. 'Lightroom/export', slozka = B .. 'Lightroom',
	soubory = { 'er-6412.tif', 'er-6419.tif', 'er-6440.tif', 'er-6447.tif', 'er-6461.tif', 'er-6468.tif', 'er-6482.tif', 'er-6496.tif', 'er-6503.tif', 'er-6510.tif', 'er-6517.tif', 'er-6531.tif', 'er-6545.tif' },
	spolecne = { MaskGroupBasedCorrections = {}, PerspectiveUpright = 0, Exposure2012 = 1.25, Contrast2012 = 12, Highlights2012 = -100, Shadows2012 = 35, Whites2012 = -10, Blacks2012 = -15,
		Texture = 15, Clarity2012 = 10, Dehaze = 0, Vibrance = 10, Saturation = 0, Sharpness = 50, SharpenRadius = 1.0, SharpenEdgeMasking = 30,
		SaturationAdjustmentBlue = -30, SaturationAdjustmentOrange = 10 },
}
