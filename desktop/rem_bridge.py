from __future__ import annotations

from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import mmap
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, HTTPCookieProcessor
from urllib.error import URLError
from importlib import metadata
from http.cookiejar import MozillaCookieJar, LoadError
import base64
import json
import os
import re
import secrets
import stat
import struct
import zlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parent
OLD = ROOT.with_name('Rem-Downloader-v1.0.0')
ENGINE = ROOT / 'legacy' if (ROOT / 'legacy' / 'download_cli.py').is_file() else OLD
sys.path.insert(0, str(ENGINE))
_previous_bytecode = sys.dont_write_bytecode
_original_stdout = sys.stdout
_quiet_stdout = open(os.devnull, 'w', encoding='utf-8') if _original_stdout is None else None
sys.dont_write_bytecode = True
try:
    if _quiet_stdout is not None:
        sys.stdout = _quiet_stdout
    import download_cli as cli
    import bilibili_danmaku as bili
finally:
    sys.dont_write_bytecode = _previous_bytecode
    sys.stdout = _original_stdout
    if _quiet_stdout is not None:
        _quiet_stdout.close()

PLATFORMS = {
    'youtube': ('YouTube', 'youtube.com', 'youtu.be', 'youtube-nocookie.com'),
    'bilibili': ('哔哩哔哩', 'bilibili.com', 'b23.tv'),
    'douyin': ('抖音', 'douyin.com', 'iesdouyin.com'),
    'tiktok': ('TikTok', 'tiktok.com'),
    'x': ('X', 'x.com', 'twitter.com', 't.co'),
    'instagram': ('Instagram', 'instagram.com', 'instagr.am'),
    'vimeo': ('Vimeo', 'vimeo.com'),
    'facebook': ('Facebook', 'facebook.com', 'fb.watch', 'fb.com'),
    'twitch': ('Twitch', 'twitch.tv'),
    'kuaishou': ('快手', 'kuaishou.com', 'gifshow.com'),
    'weibo': ('微博', 'weibo.com', 'weibo.cn'),
    'xiaohongshu': ('小红书', 'xiaohongshu.com', 'xhslink.com'),
    'reddit': ('Reddit', 'reddit.com', 'redd.it'),
    'dailymotion': ('Dailymotion', 'dailymotion.com', 'dai.ly'),
    'soundcloud': ('SoundCloud', 'soundcloud.com', 'snd.sc'),
}
COOKIE_LINKS = {
    'youtube':'https://www.youtube.com/watch?v=abcdefghijk',
    'bilibili':'https://www.bilibili.com/video/BV1xx411c7mD',
    'douyin':'https://www.douyin.com/video/1234567890123456789',
    'x':'https://x.com/example/status/1234567890123456789',
    'tiktok':'https://www.tiktok.com/@example/video/1234567890123456789',
    'instagram':'https://www.instagram.com/p/AbCd1234/',
    'vimeo':'https://vimeo.com/12345678',
    'facebook':'https://www.facebook.com/watch/?v=123456789012345',
    'twitch':'https://www.twitch.tv/videos/123456789',
    'weibo':'https://weibo.com/1234567890/ABCDEFGHI',
    'xiaohongshu':'https://www.xiaohongshu.com/explore/1234567890abcdef12345678',
    'reddit':'https://www.reddit.com/r/videos/comments/ab1234/sample/',
    'dailymotion':'https://www.dailymotion.com/video/xyz123',
    'soundcloud':'https://soundcloud.com/example/example',
}
COOKIE_HEADER = re.compile(rb'^(?:\xef\xbb\xbf)?# (?:Netscape )?HTTP Cookie File(?:\r?$)',re.M)
COOKIE_ROW = re.compile(
    rb'^(?:#HttpOnly_)?\.?([a-z0-9.-]+)\t(?:TRUE|FALSE)\t/[^\r\n\t]*\t(?:TRUE|FALSE)\t([0-9]*)\t([^\t\r\n]+)\t(?=[^\r\n])',
    re.M | re.I,
)
COOKIE_MARKERS = {
    'youtube': {b'SAPISID', b'__Secure-1PAPISID', b'__Secure-3PAPISID'},
    'bilibili': {b'SESSDATA'},
}
COOKIE_MARKER_HOSTS = {
    'youtube': ('www.youtube.com', 'youtube.com'),
    'bilibili': ('api.bilibili.com', 'bilibili.com'),
}
COOKIE_LIMIT = 16 * 1024 * 1024
IMAGE_LIMIT = 3 * 1024 * 1024
BILI_NAV = 'https://api.bilibili.com/x/web-interface/nav'
BILI_HEADERS = {'Referer':'https://www.bilibili.com/', 'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0.0.0 Safari/537.36'}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def _cookie_records(structure, domains, platform=''):
    if not COOKIE_HEADER.match(structure):
        return [], False
    now = int(time.time())
    records = []
    markers = COOKIE_MARKERS.get(platform)
    auth_marker = not markers
    login_info = platform != 'youtube'
    for match in COOKIE_ROW.finditer(structure):
        host = match[1].decode('ascii').rstrip('.').lower()
        raw_expiry = match[2]
        if len(raw_expiry) > 14 or (raw_expiry and int(raw_expiry) != 0 and int(raw_expiry) <= now):
            continue
        if not any(host == domain or host.endswith('.' + domain) for domain in domains):
            continue
        end = structure.find(b'\n',match.end())
        if end < 0:
            end = len(structure)
        if end - match.start() > 16384:
            continue
        exp_start,exp_end = match.span(2) if raw_expiry and int(raw_expiry) == 0 else (end,end)
        records.append((match.start(),exp_start,exp_end,end))
        if markers and host in COOKIE_MARKER_HOSTS[platform]:
            if match[3] in markers:
                auth_marker = True
            elif match[3] == b'LOGIN_INFO':
                login_info = True
    return records, auth_marker and login_info

def cookie_has_site(path, domains, platform=''):
    if not path:
        return False
    try:
        with Path(path).open('rb') as inp:
            if not 0 < os.fstat(inp.fileno()).st_size <= COOKIE_LIMIT:
                return False
            with mmap.mmap(inp.fileno(), 0, access=mmap.ACCESS_READ) as structure:
                records, marker = _cookie_records(structure,domains,platform)
                return bool(records and marker)
    except (ValueError, OSError):
        return False

def write_site_cookie(source, target, platform):
    _, *domains = PLATFORMS[platform]
    with Path(source).open('rb') as inp:
        if not 0 < os.fstat(inp.fileno()).st_size <= COOKIE_LIMIT:
            return False
        with mmap.mmap(inp.fileno(),0,access=mmap.ACCESS_READ) as structure:
            records, marker = _cookie_records(structure,domains,platform)
            if not records or not marker:
                return False
            with Path(target).open('xb') as out:
                out.write(b'# Netscape HTTP Cookie File\n')
                for start,exp_start,exp_end,end in records:
                    for begin,stop in ((start,exp_start),(exp_end,end)):
                        record = memoryview(structure)[begin:stop]
                        try:
                            out.write(record)
                        finally:
                            record.release()
                    out.write(b'\n')
    return True

def verify_bili_session(path):
    jar = MozillaCookieJar()
    try:
        jar.load(str(path), ignore_discard=True)
        opener = build_opener(NoRedirect(),HTTPCookieProcessor(jar))
        with opener.open(Request(BILI_NAV, headers=BILI_HEADERS), timeout=6) as response:
            raw = response.read(256 * 1024 + 1)
        if len(raw) > 256 * 1024:
            return None
        data = json.loads(raw)
        body = data.get('data')
        if data.get('code') == 0 and isinstance(body,dict) and isinstance(body.get('isLogin'),bool):
            return body['isLogin']
        if data.get('code') == -101:
            return False
    except (OSError, URLError, LoadError, ValueError, AttributeError):
        pass
    return None

def bili_thumbnail_url(url):
    if not isinstance(url, str) or not url or any(c in url for c in '\\\r\n\t'):
        return ''
    if url.startswith('//'):
        url = 'https:' + url
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ('http','https') or parsed.username is not None or parsed.password is not None or parsed.port not in (None,80,443):
            return ''
        host = parsed.hostname or ''
        if not any(host == site or host.endswith('.'+site) for site in ('hdslb.com','biliimg.com','bilivideo.com','bilivideo.cn')):
            return ''
        return urlunsplit(('https',host,parsed.path or '/',parsed.query,''))
    except ValueError:
        return ''

def image_content_type(data):
    if data.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    if data[:6] in (b'GIF87a', b'GIF89a'):
        return 'image/gif'
    if data[4:8] == b'ftyp' and data[8:12] in (b'avif',b'avis'):
        return 'image/avif'
    return ''

WALLPAPER_MAX_BYTES = 8 * 1024 * 1024
WALLPAPER_MAX_SIDE = 8192
WALLPAPER_MAX_PIXELS = 36_000_000
WALLPAPER_TYPES = {'image/png','image/jpeg','image/webp'}
WALLPAPER_DEFAULTS = {'theme':'light','wallpaper_enabled':'off','wallpaper_brightness':'100'}
JPEG_SOF = {0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf}

def wallpaper_dimensions(data):
    mime = image_content_type(data)
    size = len(data)
    dimensions = None
    if not 24 <= size <= WALLPAPER_MAX_BYTES or mime not in WALLPAPER_TYPES:
        raise ValueError('仅支持有效的 PNG、JPG 或 WebP 图片，最大 8 MB')
    if mime == 'image/png':
        pos, pixel_data = 8, False
        while pos + 12 <= size:
            length, kind = struct.unpack_from('>I4s',data,pos)
            tail = pos + length + 12
            if tail > size or (zlib.crc32(memoryview(data)[pos+4:tail-4]) & 0xffffffff) != struct.unpack_from('>I',data,tail-4)[0]:
                break
            if kind == b'IHDR':
                if pos != 8 or length != 13:
                    break
                dimensions = struct.unpack_from('>II',data,pos+8)
            elif kind in (b'acTL',b'fcTL',b'fdAT'):
                break
            elif kind == b'IDAT' and length > 0:
                pixel_data = True
            elif kind == b'IEND' and length == 0 and tail == size and pixel_data:
                return _valid_wallpaper_dimensions(mime, dimensions)
            pos = tail
    elif mime == 'image/jpeg':
        pos = 2
        while pos + 4 <= size and data[pos] == 0xff:
            while pos < size and data[pos] == 0xff:
                pos += 1
            if pos + 3 >= size:
                break
            marker, length = struct.unpack_from('>BH',data,pos)
            tail = pos + length + 1
            if length < 2 or tail > size:
                break
            if marker in JPEG_SOF and length >= 8:
                height,width = struct.unpack_from('>HH',data,pos+4)
                dimensions = (width,height)
            if marker == 0xda and data[-2:] == b'\xff\xd9':
                return _valid_wallpaper_dimensions(mime, dimensions)
            pos = tail
    elif mime == 'image/webp' and size == struct.unpack_from('<I',data,4)[0] + 8:
        pos, valid_frame = 12, False
        while pos + 8 <= size:
            kind, length = struct.unpack_from('<4sI',data,pos)
            body, tail = pos + 8, pos + 8 + length + (length & 1)
            if tail > size or kind in (b'ANIM',b'ANMF'):
                break
            if kind == b'VP8X' and length == 10:
                if data[body] & 2:
                    break
                dimensions = tuple(1+int.from_bytes(data[i:i+3],'little') for i in (body+4,body+7))
            elif kind == b'VP8 ' and length >= 10 and data[body+3:body+6] == b'\x9d\x01\x2a':
                fw,fh = (v & 0x3fff for v in struct.unpack_from('<HH',data,body+6))
                if dimensions and dimensions != (fw,fh):
                    break
                dimensions = (fw,fh)
                valid_frame = bool(fw and fh)
            elif kind == b'VP8L' and length >= 5 and data[body] == 0x2f:
                bits = struct.unpack_from('<I',data,body+1)[0]
                fw,fh = 1+(bits & 0x3fff),1+((bits >> 14) & 0x3fff)
                if dimensions and dimensions != (fw,fh):
                    break
                dimensions = (fw,fh)
                valid_frame = True
            pos = tail
            if pos == size and valid_frame:
                return _valid_wallpaper_dimensions(mime,dimensions)
    raise ValueError('图片已损坏或不是受支持的静态背景')

def _valid_wallpaper_dimensions(mime, dimensions):
    if not dimensions:
        raise ValueError('未识别到图片尺寸')
    width,height = dimensions
    if not 0 < width <= WALLPAPER_MAX_SIDE or not 0 < height <= WALLPAPER_MAX_SIDE or width*height > WALLPAPER_MAX_PIXELS:
        raise ValueError('图片尺寸过大，最长边不能超过 8192 像素')
    return mime, width, height

def read_wallpaper_file(path):
    with Path(path).open('rb') as inp:
        desc = os.fstat(inp.fileno())
        if not stat.S_ISREG(desc.st_mode) or not 0 < desc.st_size <= WALLPAPER_MAX_BYTES:
            raise ValueError('请选择 8 MB 以内的静态图片')
        data = inp.read(WALLPAPER_MAX_BYTES + 1)
    mime,width,height = wallpaper_dimensions(data)
    return data,mime,width,height

def wallpaper_data(data,mime,width,height):
    return {'configured':True,'data_url':'data:'+mime+';base64,'+base64.b64encode(data).decode('ascii'),
            'mime':mime,'width':width,'height':height}

def _subtitle_languages(options):
    requested = options.get('subtitle_languages')
    if requested in (None,[]):
        requested = [options.get('subtitle_language') or 'all']
    if not isinstance(requested,list) or len(requested) > 32:
        raise ValueError('字幕语言选项无效')
    if requested in ([],['all']):
        return 'all,-live_chat'
    if any(not isinstance(code,str) or code in ('all','live_chat')
           or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}',code) for code in requested):
        raise ValueError('字幕语言无效，请从列表重新选择')
    return ','.join('^'+re.escape(code)+'$' for code in dict.fromkeys(requested))

def fetch_bili_thumbnail(url):
    url = bili_thumbnail_url(url)
    if not url:
        return ''
    try:
        opener = build_opener(NoRedirect())
        with opener.open(Request(url,headers={**BILI_HEADERS,'Accept':'image/jpeg,image/png,image/webp,image/gif,image/avif'}),timeout=4) as response:
            mime = response.headers.get_content_type()
            length = response.headers.get('Content-Length')
            if length and int(length) > IMAGE_LIMIT:
                return ''
            start = time.monotonic()
            chunks = bytearray()
            while True:
                data = response.read1(min(65536, IMAGE_LIMIT+1-len(chunks)))
                if time.monotonic() - start > 5:
                    return ''
                if not data:
                    break
                chunks.extend(data)
                if len(chunks) > IMAGE_LIMIT:
                    return ''
            actual = image_content_type(chunks)
        if not actual or actual != mime:
            return ''
        return 'data:'+actual+';base64,'+base64.b64encode(chunks).decode('ascii')
    except (OSError, ValueError):
        return ''

PYTHON = str(Path(sys.executable).with_name('python.exe')) if Path(sys.executable).name.lower() == 'pythonw.exe' else sys.executable
STARTUP = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
MEDIA_KINDS = {'video', 'audio', 'format', 'subtitles', 'danmaku'}

class Cancelled(Exception):
    pass

def error(message):
    return {'error': message}

def identify_url(raw):
    if not isinstance(raw, str):
        return error('请粘贴完整的视频链接')
    match = re.search(r'https?://[^\s<>"\x00-\x1f]+', raw, re.I)
    if not match:
        return error('请粘贴完整的视频链接')
    url = match[0].rstrip(')]}，。；！？）】')
    try:
        value = urlsplit(url)
        host = value.hostname.lower() if value.hostname else ''
        if not host or value.username is not None or value.password is not None or '\\' in url:
            raise ValueError
        if value.port is not None and not (1 <= value.port <= 65535):
            raise ValueError
    except ValueError:
        return error('链接无效，请使用不含登录凭据的 HTTP(S) 地址')
    for key, (label, *domains) in PLATFORMS.items():
        if any(host == domain or host.endswith('.' + domain) for domain in domains):
            return {'url': url, 'platform': key, 'label': label}
    return {'url': url, 'platform': 'other', 'label': host}

def _num(value):
    return int(value) if isinstance(value, (float, int)) and 0 < value < 10**16 else None

def normalize_probe(data, merge):
    formats = []
    for row in data.get('formats') or []:
        if not isinstance(row, dict) or not row.get('format_id') or row.get('ext') == 'mhtml' or row.get('has_drm'):
            continue
        size = _num(row.get('filesize'))
        approx = _num(row.get('filesize_approx'))
        formats.append({
            'id': str(row['format_id']), 'height': _num(row.get('height')), 'ext': row.get('ext') or '',
            'vcodec': row.get('vcodec') or 'none', 'acodec': row.get('acodec') or 'none',
            'note': row.get('format_note') or row.get('resolution') or '',
            'filesize': size or approx, 'filesize_approx': size is None and approx is not None,
            'fps': _num(row.get('fps')), 'tbr': _num(row.get('tbr')),
        })
    heights = sorted({f['height'] for f in formats if f['height'] and f['vcodec'] != 'none'
                      and (merge or f['acodec'] != 'none')}, reverse=True)
    selected = data.get('requested_formats') or [data]
    sizes = [_num(f.get('filesize')) or _num(f.get('filesize_approx')) for f in selected]
    if all(sizes):
        size = sum(sizes)
        estimate = any(not _num(f.get('filesize')) for f in selected)
    else:
        v = next((f for f in reversed(formats) if f['height'] == (heights or [None])[0]
                  and f['vcodec'] != 'none' and (merge or f['acodec'] != 'none')), None)
        a = next((f for f in reversed(formats) if f['vcodec'] == 'none' and f['acodec'] != 'none'), None)
        choices = ([v, a] if v and v['acodec'] == 'none' else [v]) if v else ([a] if a else [])
        size = sum(f['filesize'] for f in choices) if choices and all(f and f['filesize'] for f in choices) else None
        estimate = size is not None
    thumbnail = data.get('thumbnail') or ''
    if not isinstance(thumbnail, str) or not re.match(r'^https?://', thumbnail, re.I):
        thumbnail = ''
    return {'title': data.get('title') or '未命名素材', 'author': data.get('uploader') or data.get('channel') or data.get('creator') or '',
            'duration': _num(data.get('duration')), 'thumbnail': thumbnail, 'heights': heights, 'formats': formats,
            'filesize': size, 'filesize_approx': estimate,
            'subtitle_languages': sorted(set(data.get('subtitles') or {}) | set(data.get('automatic_captions') or {}))}

def read_json(path, default):
    try:
        value = json.loads(path.read_text(encoding='utf-8-sig'))
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError):
        return default

def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

def redacted_command(command):
    visible = ['yt-dlp']
    safe_values = {'-f', '--merge-output-format', '--remux-video', '--audio-format',
                   '--audio-quality', '--sub-format', '--convert-subs', '--sub-langs'}
    switches = {'-x', '--no-playlist', '--skip-download', '--write-subs',
                '--write-auto-subs', '--continue', '--ignore-config', '--no-cookies'}
    for i, flag in enumerate(command):
        if flag == '--':
            if i + 1 < len(command):
                visible.append('-- ' + (urlsplit(command[i + 1]).hostname or '[链接]') + '/…')
            break
        if flag in safe_values and i + 1 < len(command):
            visible.extend((flag, command[i + 1]))
        elif flag in switches:
            visible.append(flag)
        elif flag == '--cookies':
            visible.extend((flag, '[本机文件]'))
    return ' '.join(visible)

def no_cookie(command):
    retry = list(command)
    if '--cookies' in retry:
        i = retry.index('--cookies')
        del retry[i:i+2]
        retry.insert(retry.index('--'), '--no-cookies')
    return retry

@contextmanager
def local_cookie(command):
    if '--cookies' not in command:
        yield command
        return
    index = command.index('--cookies') + 1
    with tempfile.TemporaryDirectory(prefix='rem-dlp-') as directory:
        target = Path(directory) / 'cookies.txt'
        copied = list(command)
        try:
            shutil.copyfile(command[index], target)
        except OSError:
            yield no_cookie(command)
        else:
            copied[index] = str(target)
            yield copied

def bounded(value, low, high, default):
    if value in (None, ''):
        return default
    try:
        number = int(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f'请输入 {low} 至 {high} 的整数') from None
    if not low <= number <= high:
        raise ValueError(f'请输入 {low} 至 {high} 的整数')
    return number

class Bridge:
    def __init__(self, state_dir=None):
        self._window = None
        self._state = Path(state_dir) if state_dir else Path(os.getenv('LOCALAPPDATA', Path.home())) / 'RemDownloaderGUI'
        self._lock = threading.RLock()
        self._jobs = {}
        self._events = {}
        self._processes = {}
        self._probes = {}
        self._verified_bili = {}

    def identify(self, url):
        return identify_url(url)

    def settings(self):
        legacy = read_json(OLD / 'download_settings.json', {}) if OLD.is_dir() else {}
        result = dict(cli.DEFAULTS)
        result['output'] = str(OLD / 'downloads' if OLD.is_dir() else Path.home() / 'Downloads' / 'Rem Downloader')
        if OLD.is_dir():
            result['cookies'] = str(OLD / 'Cookies' / 'youtube_cookies.txt')
            result['bilibili_cookies'] = str(OLD / 'Cookies' / 'bilibili_cookies.txt')
        local = read_json(self._state / 'settings.json', {})
        result['random_background'] = 'off'
        result.update(WALLPAPER_DEFAULTS)
        for preference in WALLPAPER_DEFAULTS:
            legacy.pop(preference, None)
        legacy.pop('random_background', None)
        values = {**legacy, **local}
        return {key: values[key] if isinstance(values.get(key), str) else default for key, default in result.items()}

    def save_settings(self, data):
        if not isinstance(data, dict):
            return error('设置格式无效')
        with self._lock:
            result = self.settings()
            try:
                for key, val in data.items():
                    if key not in result:
                        continue
                    if key == 'wallpaper_brightness' and isinstance(val,int) and not isinstance(val,bool):
                        val = str(val)
                    if not isinstance(val, str):
                        raise ValueError('设置值必须是文字')
                    val = val.strip().strip('"')
                    if key == 'wallpaper_brightness':
                        if not re.fullmatch(r'(?:100|[0-9]{1,2})',val):
                            raise ValueError('壁纸亮度须在 0 到 100 之间')
                        val = str(int(val))
                    elif key == 'theme':
                        if val not in ('dark','light'):
                            raise ValueError('主题选项无效')
                    elif key in ('backend','character','command','random_background','wallpaper_enabled'):
                        if val not in ({'installed','source'} if key == 'backend' else {'on','off'}):
                            raise ValueError('设置选项无效')
                    elif val:
                        path = Path(os.path.expandvars(val)).expanduser()
                        if not path.is_absolute():
                            path = ROOT / path
                        val = str(path.resolve())
                        if key in ('cookies', 'bilibili_cookies') and not path.is_file() and val != result[key]:
                            raise ValueError('Cookie 文件不存在')
                        if key == 'ffmpeg' and not (path.is_file() or (path / 'ffmpeg.exe').is_file()):
                            raise ValueError('未找到 FFmpeg 文件')
                        if key == 'output' and path.exists() and not path.is_dir():
                            raise ValueError('下载路径不是目录')
                    elif key == 'output':
                        continue
                    result[key] = val
                wallpaper_id = self._wallpaper_id()
                atomic_json(self._state / 'settings.json', {**result, **({'_wallpaper_id':wallpaper_id} if wallpaper_id else {})})
                self._probes.clear()
                return {**result, 'ok': True}
            except (OSError, ValueError) as exc:
                return error(str(exc))

    def _dialog(self, kind):
        if not self._window:
            return error('当前未连接桌面窗口')
        try:
            import webview
            if hasattr(webview, 'FileDialog'):
                dialog = webview.FileDialog.FOLDER if kind == 'folder' else webview.FileDialog.OPEN
            else:
                dialog = webview.FOLDER_DIALOG if kind == 'folder' else webview.OPEN_DIALOG
            start = self.settings()['output']
            filters = ('Netscape Cookie (*.txt;*.cookies)', '所有文件 (*.*)') if kind == 'cookie' else ()
            if kind == 'wallpaper':
                filters = ('静态壁纸 (*.png;*.jpg;*.jpeg;*.webp)',)
            result = self._window.create_file_dialog(dialog, directory=start if Path(start).is_dir() else '', file_types=filters)
            return {'path': (result if isinstance(result, str) else result[0]) if result else ''}
        except Exception:
            return error('无法打开文件选择窗口')

    def _wallpaper_id(self):
        ident = read_json(self._state / 'settings.json',{}).get('_wallpaper_id')
        return ident if isinstance(ident,str) and re.fullmatch(r'[0-9a-f]{32}',ident) else ''

    def _wallpaper_path(self, ident):
        if not isinstance(ident,str) or not re.fullmatch(r'[0-9a-f]{32}',ident):
            raise ValueError('壁纸标识无效')
        return self._state / 'wallpapers' / (ident+'.bin')

    def _purge_wallpaper(self, ident):
        if ident:
            try:
                self._wallpaper_path(ident).unlink(missing_ok=True)
            except (OSError,ValueError):
                pass

    def wallpaper(self):
        with self._lock:
            ident = self._wallpaper_id()
            if ident:
                try:
                    return wallpaper_data(*read_wallpaper_file(self._wallpaper_path(ident)))
                except (OSError,ValueError):
                    return {'configured':False,'error':'保存的壁纸不可用，请重新选择'}
        return {'configured':False,'data_url':'','mime':''}

    def pick_wallpaper(self):
        result = self._dialog('wallpaper')
        if 'error' in result:
            return result
        if not result.get('path'):
            return {'cancelled':True}
        try:
            data,mime,width,height = read_wallpaper_file(result['path'])
        except ValueError as exc:
            return error(str(exc))
        except OSError:
            return error('无法读取所选壁纸')
        with self._lock:
            ident = uuid.uuid4().hex
            path = self._wallpaper_path(ident)
            old_id = self._wallpaper_id()
            settings = {**self.settings(),'wallpaper_enabled':'on','random_background':'off'}
            try:
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open('xb') as out:
                    out.write(data)
                    out.flush()
                    os.fsync(out.fileno())
                atomic_json(self._state / 'settings.json', {**settings,'_wallpaper_id':ident})
            except OSError:
                self._purge_wallpaper(ident)
                return error('无法保存壁纸，已保留原来的设置')
            self._purge_wallpaper(old_id)
        return {'ok':True,'wallpaper':wallpaper_data(data,mime,width,height),'settings':settings}

    def clear_wallpaper(self):
        with self._lock:
            old_id = self._wallpaper_id()
            settings = {**self.settings(),'wallpaper_enabled':'off'}
            try:
                atomic_json(self._state / 'settings.json',settings)
            except OSError:
                return error('无法关闭当前壁纸')
            self._purge_wallpaper(old_id)
        return {'ok':True,'settings':settings}

    def select_directory(self):
        return self._dialog('folder')

    def select_file(self, kind=''):
        return self._dialog('file')

    def open_directory(self):
        output = Path(self.settings()['output'])
        try:
            output.mkdir(parents=True, exist_ok=True)
            os.startfile(str(output))
            return {'ok': True}
        except (OSError, AttributeError):
            return error('无法打开下载目录')

    def open_cookies(self):
        folder = self._state / 'cookies'
        try:
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
            return {'ok': True}
        except (OSError, AttributeError):
            return error('无法打开 Cookies 目录')

    def _old_cookie(self, current):
        if current and OLD.is_dir() and OLD != ENGINE:
            path = Path(current)
            if path.parent == ENGINE / 'Cookies':
                return str(OLD / 'Cookies' / path.name)
        return ''

    def _managed_cookie(self, platform):
        return self._state / 'cookies' / (platform + '.txt')

    def _effective_cookie(self, platform, settings, url):
        if platform not in PLATFORMS:
            return '', ''
        _, *domains = PLATFORMS[platform]
        managed = self._managed_cookie(platform)
        if cookie_has_site(managed,domains,platform):
            return str(managed), ('login_marker' if platform in COOKIE_MARKERS else 'structure')
        ordinary = cli.cookies_for_url(settings,url)
        if not ordinary and platform in COOKIE_LINKS and url != COOKIE_LINKS[platform]:
            ordinary = cli.cookies_for_url(settings,COOKIE_LINKS[platform])
        for candidate in (ordinary,self._old_cookie(ordinary)):
            if cookie_has_site(candidate,domains,platform):
                return candidate, 'login_marker' if platform in COOKIE_MARKERS else 'structure'
        return '', ''

    def _use_legacy_cookie(self, command, settings, url):
        platform = identify_url(url).get('platform')
        if platform not in PLATFORMS:
            if '--cookies' not in command:
                old = self._old_cookie(cli.cookies_for_url(settings, url))
                if cli.cookie_available(old):
                    command.remove('--no-cookies')
                    pos = command.index('--')
                    command[pos:pos] = ['--cookies', old]
            return command
        chosen, _ = self._effective_cookie(platform,settings,url)
        command = no_cookie(command)
        if chosen:
            command.remove('--no-cookies')
            pos = command.index('--')
            command[pos:pos] = ['--cookies',chosen]
        return command

    def cookie_platforms(self):
        return [{'platform':p,'label':PLATFORMS[p][0]} for p in COOKIE_LINKS]

    def pick_cookie(self, platform):
        if not isinstance(platform,str) or platform not in COOKIE_LINKS:
            return error('请先选择支持的平台')
        result = self._dialog('cookie')
        if 'error' in result:
            return result
        if not result.get('path'):
            return {'cancelled':True}
        return self._import_cookie(platform,Path(result['path']))

    def _import_cookie(self, platform, source):
        label = PLATFORMS[platform][0]
        target = self._managed_cookie(platform)
        tmp = target.with_name(target.name + '.' + uuid.uuid4().hex + '.tmp')
        try:
            target.parent.mkdir(parents=True,exist_ok=True)
            if not write_site_cookie(source,tmp,platform):
                if platform in COOKIE_MARKERS:
                    return error(f'未找到 {label} 未过期的登录 Cookie，请重新导出 Netscape 文件')
                return error(f'未找到属于 {label} 的有效 Netscape Cookie')
            if platform == 'bilibili':
                verified = verify_bili_session(tmp)
                if verified is False:
                    return error('哔哩哔哩确认该 Cookie 未登录，请重新登录后导出')
                if verified is None:
                    return error('暂时无法验证哔哩哔哩的登录状态，未替换已配置的 Cookie')
            with self._lock:
                os.replace(tmp,target)
                if platform == 'bilibili':
                    self._remember_bili(target, True)
                self._probes.clear()
            return {'ok':True,'sites':[label],'status':self.cookie_status()}
        except (OSError,ValueError):
            return error('无法读取或保存 Cookie 文件')
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def next_background_variant(self, count=3):
        if isinstance(count, bool) or not isinstance(count, int) or not 2 <= count <= 12:
            return 0
        with self._lock:
            path = self._state / 'appearance.json'
            prior = read_json(path, {}).get('variant')
            choices = [i for i in range(count) if i != prior]
            variant = secrets.choice(choices)
            try:
                atomic_json(path, {'variant': variant})
            except OSError:
                pass
            return variant

    def _bili_stamp(self, path):
        path = Path(path)
        stat = path.stat()
        return (str(path),stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns)

    def _remember_bili(self, path, result):
        try:
            stamp = self._bili_stamp(path)
        except OSError:
            return
        with self._lock:
            if len(self._verified_bili) >= 8:
                self._verified_bili.pop(next(iter(self._verified_bili)))
            self._verified_bili[stamp] = (time.monotonic(),result)

    def _bili_status(self, path):
        try:
            stamp = self._bili_stamp(path)
        except OSError:
            return None
        with self._lock:
            cached = self._verified_bili.get(stamp)
        if cached and time.monotonic() - cached[0] < (300 if cached[1] is True else 60):
            return cached[1]
        result = None
        try:
            with tempfile.TemporaryDirectory(prefix='rem-bili-') as private_dir:
                target = Path(private_dir) / 'bilibili.txt'
                if write_site_cookie(path,target,'bilibili'):
                    result = verify_bili_session(target)
            if self._bili_stamp(path) == stamp:
                self._remember_bili(path,result)
        except OSError:
            return None
        return result

    def cookie_status(self):
        settings = self.settings()
        rows = []
        for platform,url in COOKIE_LINKS.items():
            path, validation = self._effective_cookie(platform,settings,url)
            if platform == 'bilibili' and path:
                validation = 'session' if self._bili_status(path) is True else ''
            if validation:
                rows.append({'platform':platform,'label':PLATFORMS[platform][0],
                             'configured':True,'has_cookie':True,'validation':validation})
        return rows

    def detect_tools(self):
        settings = self.settings()
        ffmpeg = ''
        ffprobe = ''
        location = settings.get('ffmpeg')
        if location:
            path = Path(location)
            if path.is_dir():
                ffmpeg = str(path / 'ffmpeg.exe')
                ffprobe = str(path / 'ffprobe.exe')
            elif path.is_file():
                ffmpeg = str(path)
                ffprobe = str(path.with_name('ffprobe.exe'))
        checks = {
            'yt_dlp': ([shutil.which('yt-dlp') or ''], '--version'),
            'ffmpeg': ([ffmpeg or shutil.which('ffmpeg') or ''], '-version'),
            'ffprobe': ([ffprobe or shutil.which('ffprobe') or ''], '-version'),
            'node': ([shutil.which('node') or ''], '--version'),
        }
        if settings['backend'] == 'source':
            source = next((home / 'yt-dlp-master' / 'yt_dlp' / '__main__.py'
                           for home in (OLD,ROOT,ENGINE)
                           if (home / 'yt-dlp-master' / 'yt_dlp' / '__main__.py').is_file()), None)
            if source:
                checks['yt_dlp'] = ([PYTHON,str(source)],'--version')
            else:
                checks['yt_dlp'] = ([''],'--version')
        def test(key):
            argv, flag = checks[key]
            path = argv[-1]
            if not path or not Path(path).is_file():
                return key, {'found':False,'version':'','path':''}
            try:
                proc = subprocess.run([*argv,flag],cwd=ROOT,text=True,encoding='utf-8',errors='replace',
                                      capture_output=True,timeout=5,creationflags=STARTUP)
                lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
                reported = lines[0] if lines else ''
                if proc.returncode != 0 or not reported:
                    return key, {'found':False,'version':'','path':''}
                if key in ('ffmpeg','ffprobe'):
                    match = re.match(r'^(?:ffmpeg|ffprobe) version ([^ ]+)',reported,re.I)
                    reported = match[1] if match else ''
                elif not re.fullmatch(r'v?[0-9][\w.+-]{2,45}', reported):
                    reported = ''
                return key, {'found':bool(reported),'version':reported,'path':path if reported else ''}
            except (OSError,subprocess.TimeoutExpired):
                return key, {'found':False,'version':'','path':''}
        with ThreadPoolExecutor(max_workers=len(checks)) as pool:
            results = dict(pool.map(test,checks))
        try:
            version = metadata.version('playwright')
            results['playwright'] = {'found':True,'version':version,'path':''}
        except metadata.PackageNotFoundError:
            results['playwright'] = {'found':False,'version':'','path':''}
        candidates = [
            shutil.which('chrome'), shutil.which('msedge'),
            *(str(Path(os.environ[key]) / vendor / bin_name)
              for key in ('ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA') if os.environ.get(key)
              for vendor,bin_name in (('Google/Chrome/Application','chrome.exe'),
                                      ('Microsoft/Edge/Application','msedge.exe'))),
        ]
        browser = next((candidate for candidate in candidates if candidate and Path(candidate).is_file()),'')
        results['browser'] = {'found':bool(browser),'version':'','path':browser}
        results['python'] = {'found':True,'version':sys.version.split()[0],'path':PYTHON}
        return results

    def _command(self, settings, url, options, download=False):
        with_source = dict(settings)
        if settings['backend'] == 'source':
            for home in (OLD, ROOT, ENGINE):
                entry = home / 'yt-dlp-master' / 'yt_dlp' / '__main__.py'
                if entry.is_file():
                    cmd = cli.build_command({**settings, 'backend':'installed'}, url, options, download) if shutil.which('yt-dlp') else None
                    if cmd:
                        cmd[:1] = [PYTHON, str(entry)]
                    else:
                        cmd = [PYTHON, str(entry), *cli.common_args(settings, url), *options, '--', url]
                        if download:
                            cmd[2:2] = ['--progress', '--newline', '-P', settings['output'],
                                         '-o', '%(title)s [%(id)s] [%(height|audio)s].%(ext)s',
                                         '--print', 'before_dl:REM_META:{"title":%(title)j,"resolution":%(resolution)j}',
                                         '--print', 'after_move:REM_FILE:%(filepath)j',
                                         '--progress-template', 'download:REM_PROGRESS:%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s']
                    cmd.insert(2, '--ignore-config')
                    return self._use_legacy_cookie(cmd, settings, url)
        command = cli.build_command(with_source, url, options, download)
        command.insert(3 if with_source['backend'] == 'source' else 1, '--ignore-config')
        return self._use_legacy_cookie(command, settings, url)

    def _bili(self, url, settings, action):
        cookie, _ = self._effective_cookie('bilibili',settings,url)
        if cookie:
            try:
                return action(bili.BilibiliClient(cookie))
            except (OSError, ValueError):
                pass
        return action(bili.BilibiliClient())

    def probe(self, url):
        info = identify_url(url)
        if 'error' in info:
            return info
        url = info['url']
        settings = self.settings()
        with self._lock:
            cached = self._probes.get(url)
            if cached and time.monotonic() - cached[0] < 180:
                return cached[1]
        result, notice = None, ''
        try:
            cmd = self._command(settings, url, ['--dump-single-json', '--skip-download', '--quiet', '--socket-timeout', '12'])
            done = None
            for candidate in (cmd, no_cookie(cmd)) if '--cookies' in cmd else (cmd,):
                with local_cookie(candidate) as safe_cmd:
                    done = subprocess.run(safe_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace',
                                          cwd=ROOT, timeout=35, creationflags=STARTUP)
                if done.returncode == 0:
                    break
            if done is not None and done.returncode == 0:
                parsed = json.loads(done.stdout)
                if parsed.get('entries'):
                    parsed = next((p for p in parsed['entries'] if isinstance(p, dict)), {})
                result = normalize_probe(parsed, cli.ffmpeg_available(settings))
            elif done is not None:
                notice = self._friendly(done.stderr)
        except subprocess.TimeoutExpired:
            notice = '读取视频信息超时，请稍后重试'
        except (OSError, ValueError):
            notice = '未能读取视频信息，请检查 yt-dlp 与网络'
        bili_cover = ''
        if info['platform'] == 'bilibili':
            try:
                video = self._bili(url, settings, lambda client: client.video(url))
                bili_cover = bili_thumbnail_url(video.get('pic'))
                if result is None:
                    result = normalize_probe({'title':video['title'], 'thumbnail':video.get('pic'),
                                              'uploader':(video.get('owner') or {}).get('name'),
                                              'duration':video.get('duration')}, False)
                result['part'] = video['selected_page']
                result['parts'] = [{'id':p['page'], 'label':p['part'], 'duration':p['duration']} for p in video['pages']]
            except (OSError, ValueError):
                pass
        if result is None:
            return {**info, 'error':notice or '无法读取素材信息'}
        if info['platform'] == 'bilibili':
            cover = bili_thumbnail_url(result.get('thumbnail')) or bili_cover
            thumbnail = fetch_bili_thumbnail(cover)
            if not thumbnail and bili_cover and cover != bili_cover:
                cover = bili_cover
                thumbnail = fetch_bili_thumbnail(cover)
            result['thumbnail_source'] = cover
            result['thumbnail'] = thumbnail or cover
        result['subtitle_languages'] = [code for code in result.get('subtitle_languages',[])
                                        if isinstance(code,str) and code != 'live_chat'
                                        and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}',code)]
        result = {**result, **info}
        if notice:
            result['notice'] = notice
        with self._lock:
            if len(self._probes) >= 50:
                self._probes.pop(next(iter(self._probes)))
            self._probes[url] = (time.monotonic(), result)
        return result

    def _options(self, kind, options, settings):
        ffmpeg = cli.ffmpeg_available(settings)
        if kind == 'video':
            raw = options.get('height')
            height = None if raw in (None, '', 'best') else bounded(raw, 1, 16384, None)
            container = options.get('container') or 'original'
            if container not in ('original', 'mp4', 'mkv', 'webm'):
                raise ValueError('不支持的容器')
            fmt = cli.video_format(height, ffmpeg)
            flags = ['-f', fmt]
            if container != 'original':
                if not ffmpeg:
                    raise ValueError('修改视频封装需要 FFmpeg')
                if container == 'mp4':
                    flags += ['--merge-output-format','mp4','--remux-video','mp4']
                elif container == 'mkv':
                    flags += ['--merge-output-format','mkv','--remux-video','mkv']
                else:
                    limit = f'[height={height}]' if height else ''
                    flags = ['-f', f'bv{limit}[ext=webm]+ba[ext=webm]/b{limit}[ext=webm]',
                             '--merge-output-format','webm','--remux-video','webm']
            return flags
        if kind == 'audio':
            fmt = options.get('audio_format') or 'original'
            if fmt in ('source', 'best'):
                fmt = 'original'
            if fmt in ('m4a/aac','aac'):
                fmt = 'm4a'
            if fmt not in ('original','m4a','mp3'):
                raise ValueError('不支持的音频格式')
            if fmt != 'original':
                if not ffmpeg:
                    raise ValueError('音频转码需要 FFmpeg')
                rate = str(options.get('bitrate') or '320').upper().removesuffix('KBPS').removesuffix('K').strip()
                if rate not in ('128','192','256','320'):
                    raise ValueError('请选择 128、192、256 或 320 kbps')
                return ['-f','ba/b','-x','--audio-format',fmt,'--audio-quality',rate+'K']
            return ['-f','ba/b','-x'] if ffmpeg else ['-f','ba']
        if kind == 'format':
            fmt = str(options.get('format_id') or '').strip()
            if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*(?:\+[a-zA-Z0-9][a-zA-Z0-9_.-]*)?', fmt):
                raise ValueError('请输入格式列表里的 ID，合并示例：137+140')
            if '+' in fmt and not ffmpeg:
                raise ValueError('合并多个格式需要 FFmpeg')
            return ['-f', fmt]
        if kind == 'subtitles':
            flags = ['--skip-download','--write-subs','--write-auto-subs','--sub-langs',_subtitle_languages(options),
                     '--sub-format','srt/vtt/best' if ffmpeg else 'vtt/best']
            return flags + (['--convert-subs','srt'] if ffmpeg else [])
        return []

    def start_download(self, url, options=None):
        info = identify_url(url)
        if 'error' in info:
            return info
        if options is not None and not isinstance(options, dict):
            return error('下载选项格式无效')
        options = dict(options or {})
        kind = options.get('kind') or 'video'
        if not isinstance(kind, str) or kind not in MEDIA_KINDS:
            return error('不支持的下载类型')
        if kind == 'danmaku' and info['platform'] != 'bilibili':
            return error('ASS 弹幕只支持 B 站视频')
        settings = self.settings()
        try:
            flags = self._options(kind, options, settings)
            if kind == 'danmaku':
                for field, lo, hi, default in [('font_size',12,96,36),('opacity',10,100,85),
                                                ('danmaku_duration',3,20,8),('part',1,4096,None)]:
                    options[field] = bounded(options.get(field), lo, hi, default)
        except (ValueError, TypeError) as exc:
            return error(str(exc))
        with self._lock:
            if any(v['status'] == 'running' for v in self._jobs.values()):
                return error('当前下载尚未完成')
            if len(self._jobs) >= 50:
                key = next(iter(self._jobs))
                self._jobs.pop(key)
                self._events.pop(key, None)
            job_id = uuid.uuid4().hex
            self._jobs[job_id] = {'status':'running','progress':0,'message':'正在准备任务…','path':'','speed':'','eta':''}
            self._events[job_id] = threading.Event()
        threading.Thread(target=self._work, args=(job_id, info, options, settings, kind, flags), daemon=True).start()
        return {'id':job_id}

    def _update(self, job_id, **values):
        with self._lock:
            self._jobs[job_id].update(values)

    def job(self, job_id):
        with self._lock:
            result = self._jobs.get(str(job_id))
            return dict(result) if result else error('找不到此下载任务')

    def _terminate(self, p):
        if not p or p.poll() is not None:
            return
        if os.name == 'nt':
            try:
                subprocess.run([str(Path(os.environ['SystemRoot']) / 'System32' / 'taskkill.exe'),
                                '/PID', str(p.pid), '/T', '/F'], capture_output=True, timeout=5, creationflags=STARTUP)
                if p.poll() is not None:
                    return
            except (OSError, KeyError, subprocess.TimeoutExpired):
                pass
        try:
            p.terminate()
        except OSError:
            pass

    def cancel(self, job_id):
        job_id = str(job_id)
        with self._lock:
            if job_id not in self._events:
                return error('找不到此下载任务')
            if self._jobs[job_id]['status'] != 'running':
                return {'ok':True}
            self._events[job_id].set()
            proc = self._processes.get(job_id)
            self._update(job_id, message='正在取消…')
        self._terminate(proc)
        return {'ok':True}

    def _shutdown(self, *args):
        with self._lock:
            ids = [key for key, val in self._jobs.items() if val['status'] == 'running']
        for job_id in ids:
            self.cancel(job_id)

    def _check(self, job_id):
        if self._events[job_id].is_set():
            raise Cancelled()

    @staticmethod
    def _friendly(log):
        lower = log.lower()
        if 'requested format is not available' in lower:
            return '平台未返回所选清晰度或格式，请重新选择，不会自动降级'
        if 'not a bot' in lower or 'sign in' in lower or 'login required' in lower:
            return '平台要求登录或验证，请检查本机 Cookies 设置'
        if '403' in lower or 'forbidden' in lower:
            return '平台拒绝下载（HTTP 403），请核对权限或稍后重试'
        if 'ffmpeg' in lower and ('not found' in lower or 'not installed' in lower or 'could not' in lower):
            return '需要 FFmpeg，请在设置中配置路径'
        if 'unsupported url' in lower:
            return 'yt-dlp 暂不支持此链接'
        if 'timed out' in lower or 'temporary failure' in lower:
            return '平台请求超时，请检查网络并重试'
        if 'private' in lower or 'not available' in lower:
            return '平台未提供可用内容，请确认视频权限'
        return 'yt-dlp 未完成任务，请检查链接和网络后重试'

    def _run(self, job_id, command):
        meta, saved, logs = {}, '', []
        self._check(job_id)
        if self.settings().get('command') == 'on':
            self._update(job_id, diagnostic=redacted_command(command))
        with local_cookie(command) as safe_command:
            p = subprocess.Popen(safe_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding='utf-8', errors='replace', cwd=ROOT, creationflags=STARTUP)
            with self._lock:
                self._processes[job_id] = p
            try:
                if self._events[job_id].is_set():
                    self._terminate(p)
                for raw in p.stdout:
                    line = raw.strip()
                    if line.startswith('REM_FILE:'):
                        try:
                            saved = json.loads(line[9:])
                        except ValueError:
                            pass
                    elif line.startswith('REM_META:'):
                        try:
                            meta = json.loads(line[9:])
                            self._update(job_id, message='正在下载…')
                        except ValueError:
                            pass
                    elif line.startswith('REM_PROGRESS:'):
                        values = line[13:].split('|')
                        progress = re.search(r'(\d+(?:\.\d+)?)%', values[0])
                        if progress:
                            padded = values + ['', '']
                            self._update(job_id, progress=min(99.7,float(progress[1])),
                                         speed=padded[1].strip(), eta=padded[2].strip(), message='正在下载…')
                    elif line:
                        if 'postprocess' in line.lower() or '[Merger]' in line or '[ExtractAudio]' in line:
                            self._update(job_id, message='正在合并或转换…')
                        logs.append(line)
                        logs = logs[-30:]
                rc = p.wait()
            finally:
                if p.stdout:
                    p.stdout.close()
                with self._lock:
                    self._processes.pop(job_id, None)
            self._check(job_id)
        return rc, meta, saved, '\n'.join(logs)

    def _place(self, saved, output):
        folder = Path(output).resolve()
        path = Path(saved).resolve() if saved else None
        if not path or not path.is_file() or not path.is_relative_to(folder):
            raise ValueError('下载器未返回有效的保存位置')
        destination = folder / (path.suffix[1:].upper() or 'OTHER') / path.name
        if destination == path:
            return str(path)
        destination.parent.mkdir(exist_ok=True)
        root = destination
        index = 2
        while destination.exists():
            destination = root.with_name(f'{root.stem} ({index}){root.suffix}')
            index += 1
        shutil.move(str(path), str(destination))
        return str(destination)

    def _danmaku(self, job_id, url, options, settings):
        def run(client):
            self._check(job_id)
            video = client.video(url)
            part = options['part'] or video['selected_page']
            page = next((p for p in video['pages'] if p['page'] == part), None)
            if page is None:
                raise ValueError('分 P 不存在')
            def progress(done, total, count):
                self._check(job_id)
                self._update(job_id, progress=min(99.7,100*done/max(1,total)),
                             message=f'正在获取弹幕 · {done}/{total} 段 · {count} 条')
            messages, path = client.download(video, page, settings['output'], progress)
            self._check(job_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            root, i = path, 2
            while path.exists():
                path = root.with_name(f'{root.stem} ({i}){root.suffix}')
                i += 1
            bili.write_ass(messages, path, options['font_size'], options['opacity'], options['danmaku_duration'])
            return {'title': video['title'], 'resolution':'ASS'}, str(path)
        return self._bili(url, settings, run)

    def _browser(self, job_id, command, url):
        worker = ("import json,sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); "
                  "import douyin_browser as d; d.__file__=str(Path(sys.argv[2])/'douyin_browser.py'); "
                  "print(json.dumps(d.resolve(sys.argv[3]),ensure_ascii=False))")
        self._update(job_id, message='请在单独浏览器窗口登录并手动播放视频，最多等待 3 分钟')
        process = subprocess.Popen([PYTHON, '-B', '-X','utf8','-c',worker,str(ENGINE),str(self._state),url], cwd=ROOT,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   encoding='utf-8', errors='replace', creationflags=STARTUP)
        with self._lock:
            self._processes[job_id] = process
        try:
            if self._events[job_id].is_set():
                self._terminate(process)
            stdout, _ = process.communicate(timeout=235)
            self._check(job_id)
            data = json.loads(stdout)
            if process.returncode or not data.get('url'):
                raise ValueError('抖音浏览器未获取到视频，请确认已登录并播放')
            from douyin_browser import media_command
            return self._run(job_id, media_command(command, data))
        except subprocess.TimeoutExpired:
            self._terminate(process)
            raise ValueError('等待抖音浏览器播放超时') from None
        finally:
            with self._lock:
                self._processes.pop(job_id, None)

    def _work(self, job_id, info, options, settings, kind, flags):

        url = info['url']
        title, meta, saved = info.get('title') or info['label'], {}, ''
        status, message = 'error', '任务未完成'
        try:
            self._check(job_id)
            with self._lock:
                title = self._probes.get(url, (0, {}))[1].get('title') or title
            if kind == 'danmaku':
                meta, saved = self._danmaku(job_id, url, options, settings)
            else:
                output = Path(settings['output'])
                output.mkdir(parents=True, exist_ok=True)
                if kind == 'subtitles':
                    folder = output / ('SRT' if cli.ffmpeg_available(settings) else 'VTT')
                    folder.mkdir(exist_ok=True)
                    before = {p.name:(p.stat().st_mtime_ns, p.stat().st_size) for p in folder.iterdir() if p.is_file()}
                    cmd = self._command(settings, url, flags + ['-P',str(folder),'-o','%(title)s [%(id)s].%(ext)s'])
                else:
                    cmd = self._command(settings, url, flags, True)
                rc, meta, saved, logs = self._run(job_id, cmd)
                if rc and '--cookies' in cmd and not saved:
                    self._update(job_id, message='Cookie 尝试失败，正在无 Cookie 重试…')
                    rc, meta, saved, logs = self._run(job_id, no_cookie(cmd))
                if rc and info['platform'] == 'douyin' and kind == 'video' and options.get('browser_fallback'):
                    rc, meta, saved, logs = self._browser(job_id, cmd, url)
                if rc:
                    raise ValueError(self._friendly(logs))
                if kind == 'subtitles':
                    after = {p.name:(p.stat().st_mtime_ns, p.stat().st_size) for p in folder.iterdir() if p.is_file()}
                    if before == after and not any('already' in line.lower() for line in logs.splitlines()):
                        raise ValueError('平台未提供可保存的字幕')
                    saved = str(folder)
                else:
                    saved = self._place(saved, settings['output'])
            status, message = 'done', '下载完成'
        except Cancelled:
            status, message = 'cancelled', '已取消'
        except (ValueError, OSError) as exc:
            message = str(exc) if isinstance(exc, ValueError) else '无法完成文件操作，请检查下载路径和权限'
        except Exception:
            message = '下载未完成，请检查设置并重试'
        finally:
            self._finish_no_history(job_id, meta, title, status, saved, message)

    def _finish_no_history(self, job_id, meta, title, status, saved, message):
        with self._lock:
            self._update(job_id, status=status, message=message, path=saved if status == 'done' else '',
                         progress=100 if status == 'done' else self._jobs[job_id]['progress'],
                         title=meta.get('title') or title, **({'error':message} if status == 'error' else {}))
