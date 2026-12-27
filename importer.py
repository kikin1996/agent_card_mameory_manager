"""Read-only card scanning and verified, non-overwriting imports."""
from pathlib import Path
from datetime import date
import hashlib
import os
import shutil
import tempfile

VIDEO_ROOT = Path('/Users/kristiankaras/Documents/2026')
DRIVE_URL = 'https://drive.google.com/drive/folders/13fOUZ1uTE-1JSNfAXEADifpnsjFVMuH7'
PHOTOS = set('.jpg .jpeg .heic .heif .png .tif .tiff .dng .arw .cr2 .cr3 .nef .nrw .raf .orf .rw2 .pef .srw .raw .hif'.split())
VIDEOS = set('.mp4 .mov .mxf .mts .m2ts .avi .mkv .insv .r3d .braw'.split())
SIDECARS = {'.xmp': 'photo', '.srt': 'video', '.thm': 'video', '.lrv': 'video', '.lrf': 'video'}


def digest(path):
    result = hashlib.sha256()
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def valid_name(name):
    name = name.strip()
    if not name or name in ('.', '..') or len(name) > 120 or any(c in name for c in '/\\:\0') or any(ord(c) < 32 for c in name):
        raise ValueError('Zadej název nemovitosti bez lomítek a dvojtečky (max. 120 znaků).')
    return name


def plan_import(data, video_root=VIDEO_ROOT):
    name = valid_name(data.get('name', ''))
    day = date.fromisoformat(data.get('date', ''))
    if day.year != 2026:
        raise ValueError('Cílová složka je určena pro rok 2026. Zadej datum z roku 2026.')
    month = f'{day.month:02d}'
    drive = data.get('drive', '').strip()
    drive_root = Path(drive).expanduser().resolve() if drive else None
    if drive_root:
        cloud = (Path.home() / 'Library/CloudStorage').resolve()
        if cloud not in drive_root.parents or not drive_root.is_dir() or not any(p.startswith('GoogleDrive-') for p in drive_root.parts):
            raise ValueError('Vyber existující cílovou složku v Google Drive v Library/CloudStorage.')
        if not data.get('drive_confirmed'):
            raise ValueError('Potvrď, že vybraná složka odpovídá uloženému odkazu na Google Disk.')
    cards = data.get('cards', [])
    if not cards:
        raise ValueError('Přidej alespoň jednu kartu.')
    files, ignored = [], []
    roots = []
    for card in cards:
        if card.get('kind') not in ('camera', 'drone'):
            raise ValueError('Neplatný typ karty.')
        if not card.get('path', '').strip():
            raise ValueError('Vyber složku pro každou přidanou kartu.')
        root = Path(card['path']).expanduser().resolve()
        if not root.is_dir():
            raise ValueError(f'Karta není dostupná: {root}')
        if any(root == r or root in r.parents or r in root.parents for r in roots):
            raise ValueError('Stejná karta nebo její podsložka je vybrána vícekrát.')
        roots.append(root)
        for base, dirs, names in os.walk(root, followlinks=False, onerror=lambda err: (_ for _ in ()).throw(err)):
            dirs[:] = sorted(d for d in dirs if not d.startswith('.') and not (Path(base) / d).is_symlink())
            for filename in sorted(names):
                source = Path(base) / filename
                if filename.startswith('.') or source.is_symlink():
                    continue
                ext = source.suffix.lower()
                kind = 'photo' if ext in PHOTOS else 'video' if ext in VIDEOS else SIDECARS.get(ext)
                if not kind:
                    ignored.append(str(source))
                    continue
                dest_root = drive_root if kind == 'photo' else Path(video_root).resolve()
                folder = Path(month) / name / ('fotky' if kind == 'photo' else 'videa')
                if card['kind'] == 'drone':
                    folder /= 'fotky z dronu' if kind == 'photo' else 'videa z dronu'
                if dest_root and (dest_root == root or root in dest_root.parents or dest_root in root.parents):
                    raise ValueError('Zdrojová karta a cílová složka se nesmí překrývat.')
                stat = source.stat()
                files.append(dict(source=str(source), kind=kind, drone=card['kind'] == 'drone', size=stat.st_size,
                                  mtime=stat.st_mtime_ns, folder=str(dest_root / folder) if dest_root else None,
                                  target=str(folder / filename)))
    if not files:
        raise ValueError('Na vybraných kartách nejsou podporované fotky ani videa.')
    return dict(name=name, date=day.isoformat(), files=files, ignored=ignored,
                bytes=sum(f['size'] for f in files), missing_drive=any(f['folder'] is None for f in files))


def copy_verified(item, progress=lambda count: None):
    source = Path(item['source'])
    if item.get('kind') == 'photo' or source.suffix.lower() in PHOTOS | {'.xmp'}:
        raise ValueError('Fotky se nesmí kopírovat na interní disk ani do synchronizované složky. Nahraj je přímo z karty do Google Disku.')
    before = source.stat()
    if before.st_size != item['size'] or before.st_mtime_ns != item['mtime']:
        raise ValueError(f'Soubor se od kontroly změnil: {source.name}. Proveď novou kontrolu.')
    folder = Path(item['folder'])
    folder.mkdir(parents=True, exist_ok=True)
    source_hash = digest(source)
    index = 0
    while True:
        name = source.name if index == 0 else f'{source.stem} ({index + 1}){source.suffix}'
        target = folder / name
        if target.exists():
            if not target.is_symlink() and target.is_file() and target.stat().st_size == before.st_size and digest(target) == source_hash:
                progress(before.st_size)
                return str(target), 'already_present'
            index += 1
            continue
        break
    if shutil.disk_usage(folder).free < before.st_size * 2 + 16 * 1024 * 1024:
        raise OSError(f'Nedostatek místa v {folder}.')
    # Do not sync a staging file to Drive and then trash it remotely. Stage
    # cloud-bound media in the system temporary directory instead.
    staging_dir = None if 'CloudStorage' in folder.parts else folder
    fd, tmp = tempfile.mkstemp(prefix='.import-', suffix='.partial', dir=staging_dir)
    try:
        with os.fdopen(fd, 'wb') as output, source.open('rb') as stream:
            for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
                output.write(chunk)
                progress(len(chunk))
            output.flush()
            os.fsync(output.fileno())
        after = source.stat()
        if before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns or digest(tmp) != source_hash:
            raise OSError(f'Kontrola shody selhala: {source.name}')
        # Exclusive creation prevents overwriting, including a racing external writer.
        # Copy from verified temporary file; final verification is mandatory.
        created = False
        try:
            with target.open('xb') as output, open(tmp, 'rb') as stream:
                created = True
                shutil.copyfileobj(stream, output, 8 * 1024 * 1024)
                output.flush()
                os.fsync(output.fileno())
            if digest(target) != source_hash:
                raise OSError(f'Kontrola cílového souboru selhala: {target.name}')
            shutil.copystat(source, target)
        except Exception:
            if created:
                target.unlink(missing_ok=True)
            raise
        return str(target), 'copied'
    finally:
        Path(tmp).unlink(missing_ok=True)
