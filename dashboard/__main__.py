"""Run 'python -m dashboard' locally, or --export for a portable snapshot."""
import argparse
import base64
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time
from urllib.parse import urlsplit
import webbrowser

import irrigation
from .model import HERE, SAMPLE, build, forecast
from pathlib import Path

PUBLIC = HERE / 'public'
CACHE = HERE / '.forecast.json'
FONT = Path.home() / 'AppData/Local/Microsoft/Windows/Fonts/Satoshi-Variable.ttf'
UAE = timezone(timedelta(hours=4))


def load_weather(offline=False, *, disk_cache=True):
    if offline:
        return SAMPLE, 'snapshot'
    today = datetime.now(UAE).date()
    recent = None
    if disk_cache:
        try:
            old = json.loads(CACHE.read_text())
            forecast(old, today)
            recent = old
            if time.time()-CACHE.stat().st_mtime < 3600:
                return recent, 'cached'
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            pass
    try:
        rows = irrigation.fetch_et0(23.1583, 53.759, days=8)
        fresh = dict(zip(SAMPLE.keys(), zip(*rows)))
        fresh = json.loads(json.dumps(fresh, allow_nan=False))
        forecast(fresh,today)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        print('Forecast unavailable. Keeping dated data.', exc)
        return (recent, 'cached') if recent else (SAMPLE, 'snapshot')
    if disk_cache:
        try:
            tmp = CACHE.with_suffix('.tmp')
            tmp.write_text(json.dumps(fresh))
            tmp.replace(CACHE)
        except OSError:
            pass
    return fresh, 'live'


def render(data, portable=False, *, hosted=False):
    html = (PUBLIC/'index.html').read_text(encoding='utf8')
    for name in ('style.css','map.js','app.js'):
        content = (PUBLIC/name).read_text(encoding='utf8')
        if hosted and name == 'style.css':
            content = '\n'.join(line for line in content.splitlines() if '/*FONT*/' not in line)
            html = html.replace('<style>', '<link rel="stylesheet" href="https://api.fontshare.com/v2/css?f[]=satoshi@1&amp;display=swap"><style>')
        html = html.replace('/*'+name+'*/',content)
    html = html.replace('/*DATA*/', json.dumps(data, separators=(',',':'),allow_nan=False).replace('<',r'\u003c'))
    def asset(path,mime):
        if not portable:
            return '/'+path.name
        return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode()
    font = 'url('+asset(FONT,'font/ttf')+')' if not hosted and FONT.exists() else 'local("Satoshi Variable")'
    return (html.replace('/*FONT*/',font)
            .replace('/*CONTEXT*/',asset(PUBLIC/'context.jpg','image/jpeg'))
            .replace('/*IMAGE*/',asset(PUBLIC/'liwa.jpg','image/jpeg')).encode())


class Local(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path=='/':
            mime,body='text/html; charset=utf-8',render(self.server.data)
        elif path in ('/liwa.jpg','/context.jpg'):
            mime,body='image/jpeg',(PUBLIC/path[1:]).read_bytes()
        elif path=='/'+FONT.name and FONT.exists():
            mime,body='font/ttf',FONT.read_bytes()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store' if path=='/' else 'private, max-age=3600')
        self.end_headers()
        self.wfile.write(body)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--port',type=int,default=8765)
    cli.add_argument('--offline',action='store_true')
    cli.add_argument('--export',action='store_true')
    cli.add_argument('--open',action='store_true')
    args = cli.parse_args()
    data = build(*load_weather(args.offline))
    if args.export:
        out = HERE / 'Spoffee.html'
        out.write_bytes(render(data,True))
        print(out)
        return
    with ThreadingHTTPServer(('127.0.0.1',args.port),Local) as server:
        server.data = data
        def update():
            while True:
                time.sleep(900)
                server.data = build(*load_weather())
        if not args.offline:
            threading.Thread(target=update,daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/'
        print('Spoffee',url, data['today'],data['source'],flush=True)
        if args.open:
            webbrowser.open(url)
        server.serve_forever()


if __name__ == '__main__':
    main()
