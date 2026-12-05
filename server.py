#!/usr/bin/env python3
"""Borealis local server: serves index.html and a small search/stream API backed by yt-dlp.

Setup:   pip install -U yt-dlp
Run:     python server.py            (then open http://localhost:8000)
Options: python server.py --port 8000 --host 127.0.0.1
"""
import argparse, json, os, re, traceback, urllib.request
from urllib.parse import urlencode
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote

ID_RE = re.compile(r'^[\w-]{11}$')
HERE = os.path.dirname(os.path.abspath(__file__))
MUSIC_FIRST = False  # diubah oleh --music
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'


def ydl(**opts):
    try:
        from yt_dlp import YoutubeDL
    except ImportError:
        raise RuntimeError('yt-dlp belum terpasang. Jalankan: pip install -U yt-dlp')
    return YoutubeDL({'quiet': True, 'no_warnings': True, 'skip_download': True, 'socket_timeout': 10, 'extractor_retries': 1, **opts})


def _walk(o, key):
    if isinstance(o, dict):
        if key in o:
            yield o[key]
        for x in o.values():
            yield from _walk(x, key)
    elif isinstance(o, list):
        for x in o:
            yield from _walk(x, key)


def _runs(col):
    try:
        return [r.get('text', '') for r in col['musicResponsiveListItemFlexColumnRenderer']['text']['runs']]
    except Exception:
        return []


def ytm_search(q):
    body = {'context': {'client': {'clientName': 'WEB_REMIX', 'clientVersion': '1.20250101.01.00', 'hl': 'id', 'gl': 'ID'}},
            'query': q, 'params': 'EgWKAQIIAWoKEAkQBRAKEAMQBA=='}
    req = urllib.request.Request('https://music.youtube.com/youtubei/v1/search?prettyPrint=false',
                                 data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'User-Agent': UA,
                                          'Origin': 'https://music.youtube.com', 'Referer': 'https://music.youtube.com/'})
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode('utf-8', 'replace'))
    out, seen = [], set()
    for it in _walk(data, 'musicResponsiveListItemRenderer'):
        cols = it.get('flexColumns') or []
        if len(cols) < 2:
            continue
        title = ''.join(_runs(cols[0])).strip()
        vid = (it.get('playlistItemData') or {}).get('videoId') or next(_walk(it, 'videoId'), '')
        if not title or not ID_RE.match(vid or '') or vid in seen:
            continue
        runs = _runs(cols[1])
        artist_parts = []
        for t in runs:
            if t.strip() == '\u2022':
                break
            artist_parts.append(t)
        artist = ''.join(artist_parts).strip()
        dur = 0
        for t in reversed(runs):
            m = re.fullmatch(r'(?:(\d+):)?(\d+):(\d{2})', t.strip())
            if m:
                dur = int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
                break
        thumbs = next(_walk(it.get('thumbnail') or {}, 'thumbnails'), []) or []
        url = thumbs[-1].get('url', '') if thumbs else ''
        if re.search(r'=w\d+-h\d+', url):
            thumb = re.sub(r'=w\d+-h\d+.*$', '=w300-h300-l90-rj', url)
            art = re.sub(r'=w\d+-h\d+.*$', '=w800-h800-l90-rj', url)
        else:
            thumb = art = ''
        seen.add(vid)
        out.append({'id': vid, 'title': title, 'artist': artist, 'duration': dur,
                    'thumb': thumb or f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg', 'art': art})
    return out[:20]


def search(q):
    out, seen = [], set()

    def add(e):
        vid = e.get('id') or ''
        if not ID_RE.match(vid) or vid in seen:
            return
        seen.add(vid)
        artist = e.get('uploader') or e.get('channel') or ''
        out.append({
            'id': vid,
            'title': e.get('title') or vid,
            'artist': re.sub(r' - Topic$', '', artist),
            'duration': int(e.get('duration') or 0),
            'thumb': f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg',
            'art': '',
        })

    if MUSIC_FIRST:
        try:
            got = ytm_search(q)
            if got:
                return got
            print('[ytm] hasil kosong, memakai pencarian biasa')
        except Exception as e:
            print('[ytm] gagal:', str(e)[:300])
    sources = ['ytsearch15:' + q]
    last = None
    with ydl(extract_flat=True) as y:
        for src in sources:
            try:
                info = y.extract_info(src, download=False)
            except Exception as e:
                last = e
                print('[search] gagal:', str(e)[:300])
                continue
            for e in (info or {}).get('entries') or []:
                if e:
                    add(e)
            if out:
                break
    if not out and last:
        raise last
    return out[:20]


def suggest(q):
    url = 'https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q=' + quote(q)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=5) as r:
        data = json.loads(r.read().decode(r.headers.get_content_charset() or 'utf-8', 'replace'))
    return [x for x in data[1] if isinstance(x, str)][:8]


def lrc(params):
    qs = urlencode({k: params[k][0] for k in ('track_name', 'artist_name', 'q') if params.get(k) and params[k][0]})
    if not qs:
        return []
    req = urllib.request.Request('https://lrclib.net/api/search?' + qs, headers={'User-Agent': 'Borealis/1.0 (open source music client)'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode('utf-8', 'replace'))


def stream(vid):
    with ydl(format='bestaudio[acodec=opus]/bestaudio/best') as y:
        info = y.extract_info(f'https://www.youtube.com/watch?v={vid}', download=False)
    return {'url': info['url'], 'codec': info.get('acodec') or '', 'abr': round(info.get('abr') or 0)}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def reply(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        try:
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # browser sudah menutup permintaan (batal atau timeout)

    def do_GET(self):
        u = urlparse(self.path)
        if not u.path.startswith('/api/'):
            return super().do_GET()
        q = parse_qs(u.query)
        try:
            if u.path == '/api/ping':
                return self.reply(200, {'ok': True})
            if u.path == '/api/search':
                term = (q.get('q') or [''])[0].strip()
                if not term:
                    return self.reply(400, {'error': 'q kosong'})
                return self.reply(200, {'items': search(term)})
            if u.path == '/api/suggest':
                term = (q.get('q') or [''])[0].strip()
                return self.reply(200, {'items': suggest(term) if term else []})
            if u.path == '/api/lrc':
                return self.reply(200, {'items': lrc(q)})
            if u.path == '/api/stream':
                vid = (q.get('id') or [''])[0]
                if not ID_RE.match(vid):
                    return self.reply(400, {'error': 'id tidak valid'})
                return self.reply(200, stream(vid))
            return self.reply(404, {'error': 'tidak ditemukan'})
        except Exception as e:
            traceback.print_exc()
            return self.reply(500, {'error': str(e)[:300]})


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--port', type=int, default=8000)
    ap.add_argument('--music', action='store_true', help='coba pencarian YouTube Music lebih dulu (lebih relevan, tetapi lebih lambat)')
    a = ap.parse_args()
    MUSIC_FIRST = a.music
    print(f'Borealis berjalan di http://{a.host}:{a.port}  (Ctrl+C untuk berhenti)')
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()
