#!/usr/bin/env python3
"""科研PPT工作台的本地服务（只用 Python 标准库）。

用法：
    python serve.py 路径/deck.json [--port 8765] [--no-browser]

作用：
  * 在 http://127.0.0.1:端口/ 提供工作台页面，agent 用自带浏览器（或系统浏览器）打开；
  * 工作台里的每次改动（文字、格式、位置、版式、批注、请求）实时写回 deck.json；
  * 同时生成 deck.json 同目录下的 feedback.md，列出等待 AI 处理的批注和请求；
  * AI 改了 deck.json 后，工作台约 1.5 秒内自动刷新，并可对比修改前后；
  * 工作台导出的 .pptx、讲稿 .md、上传的图片都保存在 deck.json 所在文件夹。
只监听 127.0.0.1，不对外开放。
"""
import argparse
import base64
import json
import os
import re
import sys
import threading
import time
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = threading.Lock()


def args():
    ap = argparse.ArgumentParser(description='科研PPT工作台本地服务')
    ap.add_argument('deck', help='deck.json 路径（不存在时由工作台写入）')
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--no-browser', action='store_true', help='不自动打开浏览器（由 agent 用自带浏览器打开）')
    return ap.parse_args()


A = args()
DECK = os.path.abspath(A.deck)
DIR = os.path.dirname(DECK)
os.makedirs(DIR, exist_ok=True)


def version():
    try:
        st = os.stat(DECK)
        return '%d-%d' % (st.st_mtime_ns, st.st_size)
    except FileNotFoundError:
        return '0'


def safe_name(name, default='file'):
    name = os.path.basename(str(name or '')).strip()
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', name)
    return name or default


def inside(base, rel):
    p = os.path.realpath(os.path.join(base, rel))
    b = os.path.realpath(base)
    return p if (p == b or p.startswith(b + os.sep)) else None


def unique(path):
    root, ext = os.path.splitext(path)
    k = 2
    while os.path.exists(path):
        path = '%s_%d%s' % (root, k, ext)
        k += 1
    return path


def plain(v):
    v = re.sub(r'<br\s*/?>', ' / ', str(v or ''))
    v = re.sub(r'<[^>]+>', '', v)
    return (v.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
             .replace('&#39;', "'").replace('&amp;', '&'))


def lookup(slide, path, deck):
    obj = deck if path.startswith('@') else slide
    for k in path.lstrip('@').split('.'):
        if obj is None:
            return None
        if isinstance(obj, list):
            obj = obj[int(k)] if k.isdigit() and int(k) < len(obj) else None
        elif isinstance(obj, dict):
            obj = obj.get(k)
        else:
            return None
    return obj


def write_feedback(deck):
    slides = deck.get('slides') or []
    page = {s.get('id'): i + 1 for i, s in enumerate(slides)}
    byid = {s.get('id'): s for s in slides}
    notes = [n for n in deck.get('notes') or [] if n.get('st') in ('open', 'queued')]
    reqs = [r for r in deck.get('requests') or [] if r.get('st') == 'queued']
    lines = ['# 工作台待处理事项', '',
             '由工作台自动生成，内容来自 deck.json，请勿手动编辑本文件。', '']
    if not notes and not reqs:
        lines.append('目前没有待处理的批注或请求。')
    if reqs:
        lines += ['## 请求（requests）', '']
        for r in reqs:
            where = '第 %s 页' % page.get(r.get('slide'), '?') if r.get('slide') else '全稿'
            lines.append('- [%s] %s · %s：%s' % (r.get('id'), where, r.get('kind'), plain(r.get('text')) or '（无补充说明）'))
        lines.append('')
    if notes:
        lines += ['## 批注（notes）', '']
        for n in notes:
            s = byid.get(n.get('slide')) or {}
            cur = lookup(s, n.get('t') or '', deck) if n.get('t') else None
            if re.search(r'\.(fig|extraFigs\.\d+)$', n.get('t') or '') and isinstance(cur, str):
                cur = '图片 %s：%s' % (cur, ((deck.get('assets') or {}).get(cur) or {}).get('cap', ''))
            if isinstance(cur, (dict, list)):
                cur = json.dumps(cur, ensure_ascii=False)[:160]
            flag = '已交给AI' if n.get('st') == 'queued' else '未发送'
            lines.append('- [%s] 第 %s 页 · %s · %s（%s）：%s' % (
                n.get('id'), page.get(n.get('slide'), '?'), n.get('label') or n.get('t') or '整页',
                n.get('t') or '-', flag, plain(n.get('text'))))
            if cur:
                lines.append('  - 当前内容：%s' % plain(cur)[:200])
        lines.append('')
    lines += ['处理方法见 workbench/SCHEMA.md：改 deck.json 的 slides，'
              '把处理过的 notes / requests 的 st 改为 "done" 并写一句 reply。']
    tmp = os.path.join(DIR, '.feedback.md.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    os.replace(tmp, os.path.join(DIR, 'feedback.md'))


FB = {'v': None}


def refresh_feedback(v):
    """AI 直接改了 deck.json 时，也重新生成 feedback.md。"""
    if v == FB['v'] or v == '0':
        return
    FB['v'] = v
    try:
        with LOCK, open(DECK, encoding='utf-8') as f:
            write_feedback(json.load(f))
    except Exception:
        pass


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=HERE, **k)

    def log_message(self, fmt, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def send_json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return self.rfile.read(n) if n else b''

    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        if p == '/api/ping':
            return self.send_json({'ok': True, 'deck': os.path.basename(DECK), 'dir': DIR})
        if p == '/api/version':
            v = version()
            refresh_feedback(v)
            return self.send_json({'version': v})
        if p == '/api/deck':
            with LOCK:
                deck = None
                if os.path.exists(DECK):
                    try:
                        with open(DECK, encoding='utf-8') as f:
                            deck = json.load(f)
                    except (ValueError, OSError) as e:
                        return self.send_json({'deck': None, 'version': version(), 'error': 'deck.json 解析失败：%s' % e})
                return self.send_json({'deck': deck, 'version': version()})
        if p.startswith('/deck/'):
            rel = unquote(p[len('/deck/'):])
            fp = inside(DIR, rel)
            if fp and os.path.isfile(fp):
                return self.send_file(fp)
            fp = inside(HERE, rel)  # 示例稿的图片在工作台目录里
            if fp and os.path.isfile(fp):
                return self.send_file(fp)
            return self.send_error(404)
        if p.startswith('/api/'):
            return self.send_error(404)
        return super().do_GET()

    def send_file(self, fp):
        with open(fp, 'rb') as f:
            data = f.read()
        self.send_response(200)
        self.send_header('Content-Type', self.guess_type(fp))
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_PUT(self):
        if urlparse(self.path).path != '/api/deck':
            return self.send_error(404)
        try:
            deck = json.loads(self.body().decode('utf-8'))
            assert isinstance(deck, dict) and isinstance(deck.get('slides'), list)
        except Exception:
            return self.send_json({'ok': False, 'error': '不是有效的 deck.json'}, 400)
        with LOCK:
            tmp = DECK + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(deck, f, ensure_ascii=False, indent=1)
            os.replace(tmp, DECK)
            try:
                write_feedback(deck)
            except Exception as e:  # feedback 只是辅助，不影响保存
                print('feedback.md 生成失败：', e, file=sys.stderr)
            FB['v'] = version()
            return self.send_json({'ok': True, 'version': FB['v']})

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == '/api/equation':
            # Local requests only. No document, file name or command comes from the client.
            if self.headers.get_content_type() != 'application/json' or int(self.headers.get('Content-Length', 0)) > 32768:
                return self.send_json({'error': '公式输入格式或长度不符合要求'}, 400)
            from equations import native_shape
            try:
                data = json.loads(self.body())
                if not isinstance(data['tex'], str) or not 0 < len(data['tex']) <= 5000:
                    raise ValueError('公式不能为空或超过 5000 个字符')
                shape = native_shape(data['tex'], data['pt'], data['id'], data['x'], data['y'], data['w'], data['h'])
                return self.send_json({'shape': shape})
            except (KeyError, TypeError, ValueError, OverflowError) as error:
                return self.send_json({'error': str(error)}, 400)
        if u.path == '/api/asset':
            try:
                j = json.loads(self.body().decode('utf-8'))
                head, b64 = j['data'].split(',', 1)
                ext = '.png' if 'png' in head else '.webp' if 'webp' in head else '.jpg'
                name = os.path.splitext(safe_name(j.get('name'), 'image'))[0] + ext
                os.makedirs(os.path.join(DIR, 'assets'), exist_ok=True)
                fp = unique(os.path.join(DIR, 'assets', name))
                with open(fp, 'wb') as f:
                    f.write(base64.b64decode(b64))
                return self.send_json({'ok': True, 'src': 'assets/' + os.path.basename(fp)})
            except Exception as e:
                return self.send_json({'ok': False, 'error': str(e)}, 400)
        if u.path == '/api/file':
            name = safe_name((parse_qs(u.query).get('name') or ['output'])[0], 'output')
            if not re.search(r'\.(pptx|md|json|txt)$', name, re.I):
                return self.send_json({'ok': False, 'error': '只允许保存 pptx/md/json/txt'}, 400)
            fp = os.path.join(DIR, name)
            with open(fp, 'wb') as f:
                f.write(self.body())
            return self.send_json({'ok': True, 'path': fp})
        return self.send_error(404)


def main():
    port = A.port
    for _ in range(30):
        try:
            srv = ThreadingHTTPServer(('127.0.0.1', port), H)
            break
        except OSError:
            port += 1
    else:
        sys.exit('找不到可用端口')
    url = 'http://127.0.0.1:%d/' % port
    if os.path.exists(DECK):
        try:
            with open(DECK, encoding='utf-8') as f:
                write_feedback(json.load(f))
        except Exception:
            pass
    print('科研PPT工作台：%s' % url)
    print('deck：%s' % DECK)
    print('按 Ctrl+C 停止。', flush=True)
    if not A.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
