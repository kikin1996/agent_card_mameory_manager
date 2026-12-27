# Správce SD karet

Aktualizace 20. 11. 2026: uživatel zakázal jakékoli místní kopie fotografií včetně mezipaměti. Fotky musí jít přímo z karty do cloudu. Původní foto-import přes Google Drive pro počítače je v kódu zablokovaný. Přímý upload v UI dosud není implementován. Níže popsaný synchronizační postup je historický a pro fotografie se nesmí používat.

Lokální aplikace pro realitní fotografie a videa. Spouští se dvojklikem na `Spustit.command`; otevře http://127.0.0.1:8765. Vyžaduje Python 3.9 nebo novější (na tomto Macu je dostupný). Okno Terminálu nech při importu otevřené.

## Použití

1. Spusť Google Drive a přihlas účet. Pro úsporu místa používej streamování.
2. V aplikaci vyber složku Google Drive odpovídající uloženému odkazu. Ověřená cesta na webu je `Můj disk / Tours-3d / Fotky a videa / 2026`. Potvrď shodu složky s odkazem.
3. Vyplň nemovitost a datum focení. Měsíc se určuje podle data focení, nikoli data importu. Aktuální konfigurace je pro rok 2026.
4. Přidej karty pomocí **Vybrat…**. U karty z dronu zvol **Dron · fotky i videa**. Lze vybrat i jednotlivou složku zakázky na kartě. Import čte celý její obsah, podle data soubory nefiltruje.
5. Klikni na **Zkontrolovat soubory**, prohlédni seznam a případné nerozpoznané soubory. Potom **Spustit import**.
6. Zkontroluj výsledky. Fotky jsou po importu předané Google Drive; jejich nahrání do cloudu potvrzuje až stav synchronizace v Google Drive. Aplikace sama vzdálené nahrání neověřuje.

## Cíle

- Fotky: Google Drive, složka https://drive.google.com/drive/folders/13fOUZ1uTE-1JSNfAXEADifpnsjFVMuH7 → měsíc / nemovitost / fotky / fotky z dronu.
- Videa: `/Users/kristiankaras/Documents/2026` → měsíc / nemovitost / videa / videa z dronu.
- Fotky se nekopírují do místního adresáře pro videa. Google Drive ale používá lokální cache a dočasně potřebuje volné místo.

## Chování importu

Originály zůstávají na kartě. Aplikace nic nemaže ani neformátuje. RAW/JPEG/HEIC a běžné video formáty rozděluje podle přípony; XMP patří k fotkám, SRT/LRV/LRF/THM k videím. Ostatní soubory vypíše jako nerozpoznané. Symbolické odkazy a skryté soubory přeskočí.

Každý soubor kontroluje pomocí SHA-256. Shodný obsah se stejným názvem přeskočí. Jiný obsah se stejným názvem uloží s číselnou příponou. Kopírování používá dočasný soubor (u Google Drive mimo synchronizovanou složku) a následně výhradní vytvoření cíle, proto potřebuje místo přibližně na dvě kopie aktuálního souboru. Při chybě kopírování pokračuje dalšími soubory a chyby vypíše. Po havárii může zůstat neúplná kopie nebo skrytý `.partial` soubor; originál je stále na kartě. Opakování importu neúplnou kopii nepovažuje za úspěšnou shodu.

Výsledky se ukládají do `logs/`, nastavení Google Drive do `settings.json`. Aplikace naslouchá jen na 127.0.0.1, změnové požadavky chrání tokenem a kontrolou původu. Nespouštěj více instancí aplikace současně.

## Ověření

`python3 -m unittest discover -s tests -v`

Testy používají dočasné složky a žádná skutečná média. Ověřují třídění, opakování importu, kolize názvů, změněný zdroj, neplatné vstupy, symlinky, překryv zdroje s cílem a úklid po chybě. Živý import z SD karty a dokončené cloudové nahrání se musí ověřit na první zakázce.

Google Drive pro počítače: https://support.google.com/drive/answer/10838124?hl=cs
