-- TOURS-3D: uprava HDR fotek pomoci Lightroomu (podsystem vedle vlastniho HDR systemu v hdr/)
return {
	LrSdkVersion = 13.0,
	LrSdkMinimumVersion = 13.0,
	LrToolkitIdentifier = 'cz.tours3d.hdr.lightroom',
	LrPluginName = 'TOURS-3D HDR',
	LrInitPlugin = 'Init.lua',
	LrForceInitPlugin = true,
	LrLibraryMenuItems = {
		{ title = '5. Automaticky: import + HDR + úprava + export', file = 'AutoMenu.lua' },
		{ title = '0. Test masek (vybraná fotka)', file = 'TestMasek.lua' },
		{ title = '0b. Test posuvníků (vybraná fotka)', file = 'TestParam.lua' },
		{ title = '1. Import sérií (Brno Byt 1)', file = 'Import.lua' },
		{ title = '2. Sloučit HDR (všechny série)', file = 'Sloucit.lua' },
		{ title = '3. Úprava + masky (vybrané HDR)', file = 'Upravit.lua' },
		{ title = '3a. Úprava testovacích fotek (5)', file = 'UpravitTest.lua' },
		{ title = '4. Export HDR pro srovnání', file = 'ExportSrovnani.lua' },
	},
	LrExportMenuItems = {
		{ title = '0. Test masek (vybraná fotka)', file = 'TestMasek.lua' },
		{ title = '3. Úprava + masky (vybrané HDR)', file = 'Upravit.lua' },
	},
	VERSION = { major = 0, minor = 2, revision = 0 },
}
