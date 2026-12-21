"""Offline sign-label review. No writes to the evaluation labels or video catalog."""
import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sys
import threading
import webbrowser
from urllib.parse import urlsplit

import cv2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from src.video_catalog import load_catalog, read_json, sha256

WORK = ROOT / 'artifacts/runs/ground_truth'
ASSETS = {'/': ('index.html', 'text/html'), '/editor.js': ('editor.js', 'text/javascript'),
          '/editor.css': ('editor.css', 'text/css')}


class Conflict(Exception):
    pass


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def encode(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False).encode('utf8')


def atomic_write(path, data):
    tmp = path.with_suffix('.' + secrets.token_hex(6) + '.tmp')
    try:
        with tmp.open('xb') as fh:
            fh.write(encode(data))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def initial_clips():
    seeds = read_json(HERE / 'suggestions.json')
    videos = load_catalog(ROOT / 'configs/video_catalog.json')
    check(len(videos) == len(seeds) == 6, 'Cần đúng sáu video trong danh mục.')
    clips = []
    for i, video in enumerate(videos, 1):
        key = video['video_id']
        seed = seeds[key]
        path = ROOT / video['video_path']
        check(video['sha256'] == seed['sha256'] == sha256(path), f'Video {key} đã thay đổi.')
        polygons = read_json(ROOT / video['roi_path'])['polygons']
        items = []
        for number, name, box, label, note in seed['signs']:
            items.append(dict(id=f'V{i}_OBJ_{number}', name=name, box=box, start=0, end=10,
                              label={'V': 'VIOLATION', 'N': 'NORMAL', 'U': 'UNKNOWN'}[label],
                              note=note, approved=False, removed=False))
        clips.append(dict(key=key, file=path.name, path=video['video_path'], sha256=seed['sha256'],
                          roi=polygons, fps=24, frames=240, width=1280, height=720, items=items))
    return clips


def validate(items, index):
    check(isinstance(items, list) and len(items) <= 300, 'Danh sách không hợp lệ.')
    ids = set()
    for t in items:
        check(isinstance(t, dict) and set(t) == {'id','name','box','start','end','label','note',
                                                  'approved','removed'}, 'Thiếu trường nhãn.')
        code = t['id']
        check(isinstance(code, str) and re.fullmatch(fr'V{index}_OBJ_[1-9][0-9]{{0,7}}', code)
              and code not in ids, 'Mã biển sai hoặc trùng.')
        ids.add(code)
        check(isinstance(t['name'], str) and 0 < len(t['name'].strip()) <= 120
              and isinstance(t['note'], str) and len(t['note']) <= 800, 'Kiểm tra tên và ghi chú.')
        check(type(t['approved']) is bool and type(t['removed']) is bool
              and t['label'] in ('VIOLATION','NORMAL','UNKNOWN')
              and not (t['approved'] and t['label'] == 'UNKNOWN'), 'Cần phân loại trước khi duyệt.')
        box = t['box']
        check(isinstance(box, list) and len(box) == 4 and all(type(a) is int for a in box)
              and 0 <= box[0] < box[2] <= 1280 and 0 <= box[1] < box[3] <= 720,
              'Khung biển nằm ngoài ảnh hoặc không có diện tích.')
        check(all(type(t[k]) in (float, int) and 0 <= t[k] <= 10 for k in ('start','end'))
              and t['start'] < t['end'], 'Khoảng thời gian phải nằm trong 0–10 giây.')


class Store:
    def __init__(self, folder):
        self.lock = threading.RLock()
        self.clips = initial_clips()
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / 'draft.json'
        if not self.path.exists():
            atomic_write(self.path, self.payload(self.clips, 0))
        self.read()

    def payload(self, clips, version):
        check(isinstance(clips, list) and len(clips) == len(self.clips), 'Thiếu video.')
        rows = []
        for i, (c, source) in enumerate(zip(clips, self.clips), 1):
            check(isinstance(c, dict) and c.get('key') == source['key']
                  and c.get('sha256') == source['sha256'], 'Sai phiên bản video.')
            validate(c.get('items'), i)
            rows.append(dict(key=c['key'], sha256=c['sha256'], items=c['items']))
        return dict(version=version, clips=rows)

    def read(self):
        with self.lock:
            data = read_json(self.path)
            state = self.payload(data['clips'], data['version'])
            for row, clip in zip(state['clips'], self.clips):
                row.update({k:v for k,v in clip.items() if k != 'items'})
            return state

    def current(self, version):
        state = self.read()
        if state['version'] != version:
            raise Conflict('Bản nháp đã đổi ở tab khác. Tải lại trang để dùng bản mới.')
        return state

    def save(self, clips, version):
        with self.lock:
            old = self.current(version)
            new = self.payload(clips, version+1)
            atomic_write(self.folder / 'previous.json', self.payload(old['clips'],version))
            atomic_write(self.path, new)
            return new['version']

    def export(self, scope, version):
        with self.lock:
            clips = self.current(version)['clips']
            if scope == 'first3':
                clips = clips[:3]
            elif scope in ('1','2','3','4','5','6'):
                clips = [clips[int(scope)-1]]
            else:
                check(scope == 'all', 'Chọn phạm vi xuất.')
            now = datetime.now().astimezone()
            sources, rows = {}, []
            for c in clips:
                active = [t for t in c['items'] if not t['removed']]
                check(active and all(t['approved'] for t in active),
                      f"{c['file']} cần ít nhất một biển và phải duyệt hết các biển còn giữ.")
                sources[c['key']] = dict(path=c['path'], source_type='AI_GENERATED', location=None,
                                         sha256=c['sha256'], fps=c['fps'], total_frames=c['frames'],
                                         duration_sec=c['frames']/c['fps'])
                for t in active:
                    rows.append(dict(video_id=c['key'], object_id=t['id'], description=t['name'],
                                     approx_box_xyxy=t['box'], appearance_time_range_sec=[t['start'], t['end']],
                                     ground_truth_label=t['label'], justification=t['note']))
            result = dict(metadata=dict(source_type='AI_GENERATED', purpose='labeled_evaluation',
                                       field_recording=False, reviewed_at=now.isoformat(), revision=version,
                                       scope=scope, assisted_annotation=True,
                                       methodology='Đề xuất có hỗ trợ YOLO26n và rà hình. Người dùng duyệt từng biển. Một hộp tham chiếu và một khoảng thời gian mỗi biển.'),
                          video_sources=sources, ground_truth_items=rows)
            target = self.folder / f"gt_{scope}_{now:%Y%m%d_%H%M%S_%f}.json"
            atomic_write(target, result)
            return target


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_data(self, data, kind='application/json; charset=utf-8', code=200, extra=None):
        self.send_response(code)
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def local(self):
        return self.headers.get('Host') == self.server.address

    def do_GET(self):
        if not self.local():
            return self.send_error(403)
        route = urlsplit(self.path).path
        if route in ASSETS:
            file, kind = ASSETS[route]
            return self.send_data((HERE/file).read_bytes(), kind+'; charset=utf-8')
        if route == '/state':
            return self.send_data(encode(dict(**self.server.store.read(), token=self.server.token)))
        if route == '/draft.json':
            return self.send_data(encode(self.server.store.read()))
        if route == '/health':
            return self.send_data(b'{"app":"datn-gt-v1"}')
        match = re.fullmatch(r'/(video|poster)/([1-6])',route)
        if not match:
            return self.send_error(404)
        item = self.server.store.clips[int(match[2])-1]
        path = ROOT / item['path']
        if match[1] == 'poster':
            cap = cv2.VideoCapture(str(path))
            try:
                ok, frame = cap.read()
                if not ok:
                    return self.send_error(500)
                return self.send_data(cv2.imencode('.jpg',cv2.resize(frame,(240,135)))[1].tobytes(),'image/jpeg')
            finally:
                cap.release()
        size = path.stat().st_size
        span = self.headers.get('Range')
        headers = {'Accept-Ranges':'bytes'}
        start, end = 0, size-1
        if span:
            parts = re.fullmatch(r'bytes=([0-9]{1,12})-([0-9]{0,12})',span)
            if not parts:
                return self.send_error(416)
            start = int(parts[1])
            end = min(end,int(parts[2] or end))
            if start > end:
                return self.send_error(416)
            headers['Content-Range'] = f'bytes {start}-{end}/{size}'
        with path.open('rb') as fh:
            fh.seek(start)
            return self.send_data(fh.read(end-start+1),'video/mp4',206 if span else 200,headers)

    def do_POST(self):
        if (not self.local() or self.headers.get('Origin') != 'http://'+self.server.address
                or self.headers.get('X-Review') != self.server.token):
            return self.send_error(403)
        try:
            length = int(self.headers.get('Content-Length',0))
            check(0 < length <= 2_000_000,'Dung lượng bản nháp không hợp lệ.')
            body = json.loads(self.rfile.read(length))
            store = self.server.store
            if self.path == '/save':
                return self.send_data(encode({'version':store.save(body['clips'],body['version'])}))
            if self.path == '/export':
                file = store.export(body['scope'],body['version'])
                return self.send_data(file.read_bytes(),extra={'Content-Disposition':f'attachment; filename="{file.name}"'})
            self.send_error(404)
        except Conflict as exc:
            self.send_data(encode({'message':str(exc)}),code=409)
        except (KeyError,TypeError,ValueError) as exc:
            self.send_data(encode({'message':str(exc)}),code=400)
        except OSError:
            self.send_data(encode({'message':'Không thể ghi tệp. Kiểm tra quyền ghi hoặc dung lượng.'}),code=500)


def serve(port, folder, launch):
    url = f'http://127.0.0.1:{port}'
    try:
        server = ThreadingHTTPServer(('127.0.0.1',port), Handler)
    except OSError:
        if launch:
            from urllib.request import urlopen
            with urlopen(url+'/health',timeout=2) as reply:
                if reply.read(100) == b'{"app":"datn-gt-v1"}':
                    webbrowser.open(url)
                    return
        raise
    with server:
        server.address = f'127.0.0.1:{server.server_port}'
        server.store = Store(folder)
        server.token = secrets.token_urlsafe()
        print(f'Gán nhãn biển   {url}   |   Ctrl+C để dừng',flush=True)
        if launch:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser',action='store_true')
    args = parser.parse_args()
    serve(8765, WORK, not args.no_browser)

