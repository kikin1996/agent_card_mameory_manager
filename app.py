#!/usr/bin/env python3
"""Local SD card manager. Python standard library only."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from importer import plan_import, copy_verified, VIDEO_ROOT, DRIVE_URL

BASE = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(32)
LOCK = threading.Lock()
PLAN = None
JOB = {'running': False, 'status': 'Připraveno', 'done': 0, 'total': 0, 'results': []}
SETTINGS = BASE / 'settings.json'


def save_json(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    os.replace(tmp, path)


def run_import(plan):
    global JOB
    def progress(count):
        with LOCK:
            JOB['done'] += count
    try:
        # Create each requested media branch, including its drone subfolder.
        for item in plan['files']:
            branch = Path(item['folder'])
            if item['drone']:
                branch = branch.parent
            (branch / ('fotky z dronu' if item['kind'] == 'photo' else 'videa z dronu')).mkdir(parents=True, exist_ok=True)
        for item in plan['files']:
            with LOCK:
                JOB['status'] = 'Kopíruji a ověřuji: ' + Path(item['source']).name
            try:
                target, result = copy_verified(item, progress)
                row = dict(source=item['source'], target=target, result=result, kind=item['kind'])
            except Exception as exc:
                row = dict(source=item['source'], result='error', error=str(exc))
            with LOCK:
                JOB['results'].append(row)
            (BASE / 'logs').mkdir(exist_ok=True)
            save_json(BASE / 'logs' / (plan['id'] + '.json'), dict(project=plan['name'], date=plan['date'], **JOB))
        with LOCK:
            errors = sum(r['result'] == 'error' for r in JOB['results'])
            JOB['status'] = f'Dokončeno s chybami: {errors}. Karty zatím nevymazávej.' if errors else 'Kopírování a kontrola shody dokončeny.'
            JOB['photos_pending_sync'] = any(i['kind'] == 'photo' for i in plan['files'])
    except Exception as exc:
        with LOCK:
            JOB['status'] = 'Import přerušen: ' + str(exc)
    finally:
        with LOCK:
            JOB['running'] = False
        (BASE / 'logs').mkdir(exist_ok=True)
        save_json(BASE / 'logs' / (plan['id'] + '.json'), dict(project=plan['name'], date=plan['date'], **JOB))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, payload, status=200, mime='application/json'):
        raw = payload.encode() if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def allowed(self, post=False):
        expected = f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host') != expected:
            self.reply({'error': 'Nepovolený host.'}, 403)
            return False
        if post and (self.headers.get('X-App-Token') != TOKEN or self.headers.get('Origin') not in (None, 'http://' + expected)):
            self.reply({'error': 'Obnov stránku aplikace.'}, 403)
            return False
        return True

    def do_GET(self):
        if not self.allowed():
            return
        if self.path == '/':
            self.reply((BASE / 'index.html').read_text().replace('__TOKEN__', TOKEN), mime='text/html')
        elif self.path == '/api/state':
            settings = json.loads(SETTINGS.read_text()) if SETTINGS.exists() else {}
            volumes = [str(p) for p in Path('/Volumes').iterdir() if p.is_dir() and p.name not in ('Macintosh HD', 'Recovery')]
            with LOCK:
                state = dict(job=dict(JOB), volumes=volumes, settings=settings, video_root=str(VIDEO_ROOT), drive_url=DRIVE_URL)
            self.reply(state)
        else:
            self.reply({'error': 'Nenalezeno'}, 404)

    def do_POST(self):
        global PLAN, JOB
        if not self.allowed(post=True):
            return
        try:
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length < 100000:
                raise ValueError('Neplatný požadavek.')
            data = json.loads(self.rfile.read(length))
            if self.path == '/api/choose':
                result = subprocess.run(['osascript', '-e', 'POSIX path of (choose folder with prompt "Vyber kartu nebo cílovou složku Google Disku")'], capture_output=True, text=True, timeout=120)
                self.reply({'path': result.stdout.strip() if result.returncode == 0 else ''})
            elif self.path == '/api/plan':
                with LOCK:
                    if JOB['running']:
                        raise ValueError('Probíhá import. Počkej na dokončení.')
                plan = plan_import(data)
                plan['id'] = secrets.token_hex(12)
                with LOCK:
                    PLAN = plan
                save_json(SETTINGS, {'drive': data.get('drive', ''), 'drive_confirmed': bool(data.get('drive_confirmed'))})
                self.reply(plan)
            elif self.path == '/api/start':
                with LOCK:
                    if JOB['running']:
                        raise ValueError('Import již běží.')
                    if PLAN is None or data.get('id') != PLAN['id']:
                        raise ValueError('Nejprve zkontroluj soubory.')
                    if PLAN['missing_drive']:
                        raise ValueError('Pro fotky nejprve nastav cílovou složku Google Disku.')
                    plan = PLAN
                    if any(item['kind'] == 'photo' for item in plan['files']):
                        raise ValueError('Přímé nahrávání fotek z karty do Google Disku v tomto UI zatím není nastavené. Kopírování fotek na interní disk je zakázané.')
                    JOB = dict(running=True, status='Připravuji import…', done=0, total=plan['bytes'], results=[])
                    PLAN = None
                threading.Thread(target=run_import, args=(plan,), daemon=False).start()
                self.reply({'ok': True})
            else:
                self.reply({'error': 'Nenalezeno'}, 404)
        except Exception as exc:
            self.reply({'error': str(exc)}, 400)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    print(f'Správce karet: http://127.0.0.1:{server.server_port}', flush=True)
    server.serve_forever()
