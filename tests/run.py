"""Builds a local copy of the app, then runs every test_* function in its own browser context."""
import argparse, asyncio, functools, glob, http.server, importlib, os, shutil, sys, threading, time, traceback
import lib, fixtures
from playwright.async_api import async_playwright

def build():
    root, b = os.path.dirname(lib.HERE), lib.BUILD; nm = os.path.join(lib.HERE, 'node_modules')
    if not os.path.isdir(nm): sys.exit('run "npm install" in tests/ first')
    os.makedirs(b, exist_ok=True); os.makedirs(lib.OUT, exist_ok=True)
    if not os.path.exists(os.path.join(b, 'pdfjs')): shutil.copytree(os.path.join(nm, 'pdfjs-dist'), os.path.join(b, 'pdfjs'), ignore=shutil.ignore_patterns('*.map', 'legacy', 'web'))
    shutil.copy(os.path.join(nm, 'pdf-lib/dist/pdf-lib.min.js'), b)
    s = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    def sub(a, c):
        nonlocal s
        assert a in s, f'the app no longer contains: {a}'
        s = s.replace(a, c)
    sub('https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/', 'pdfjs/build/'); sub('https://cdnjs.cloudflare.com/ajax/libs/pdf-lib/1.17.1/', '')
    sub('https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/', 'pdfjs/'); sub("if ('serviceWorker' in navigator) {", 'if (false) {')
    open(os.path.join(b, 'appfs.html'), 'w', encoding='utf-8').write(s)
    sub("const canFS='showOpenFilePicker' in window && 'showSaveFilePicker' in window;", 'const canFS=false;')
    open(os.path.join(b, 'app.html'), 'w', encoding='utf-8').write(s)
    fx = os.path.join(b, 'fx'); src = os.path.join(lib.HERE, 'fixtures.py'); mark = os.path.join(fx, 'logo.png')
    if not os.path.exists(mark) or os.path.getmtime(mark) < os.path.getmtime(src): fixtures.make(fx)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

async def run(names, key):
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=lib.BUILD)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    lib.BASE = f'http://localhost:{srv.server_port}/'; ok = bad = 0
    async with async_playwright() as p:
        br = await p.chromium.launch()
        for mod in names:
            m = importlib.import_module(mod); print(f'\n{mod}')
            for n, f in [(n, f) for n, f in vars(m).items() if n.startswith('test_') and callable(f) and key in n]:
                o = getattr(f, 'opts', {}); touch = o.get('touch')
                ctx = await br.new_context(viewport={'width': o.get('w', 1400), 'height': o.get('h', 900)}, has_touch=bool(touch), is_mobile=bool(touch), device_scale_factor=2 if touch else 1, accept_downloads=True, timezone_id='Asia/Bangkok')
                pg = await ctx.new_page(); a = lib.App(pg); pg.on('pageerror', lambda e, a=a: a.errors.append(str(e))); t = time.time()
                try:
                    await pg.goto(lib.BASE+('appfs.html' if o.get('fs') else 'app.html')); await a.until('typeof pages!=="undefined"')
                    msg = await asyncio.wait_for(f(a), o.get('timeout', 90)); assert not a.errors, 'page errors: '+'; '.join(a.errors[:3])
                    ok += 1; print(f'  ok    {n[5:]:<34}{time.time()-t:5.1f}s  {msg or ""}')
                except Exception as e:
                    bad += 1; tb = traceback.extract_tb(e.__traceback__); at = next((x for x in reversed(tb) if x.filename.startswith(lib.HERE) and 'run.py' not in x.filename), None)
                    print(f'  FAIL  {n[5:]:<34}{type(e).__name__}: {str(e)[:400]}{f"  (line {at.lineno}: {at.line[:140]})" if at else ""}')
                await ctx.close()
        await br.close()
    print(f'\n{ok} passed, {bad} failed'); return bad

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='*'); ap.add_argument('-k', default=''); a = ap.parse_args()
    build(); os.chdir(lib.HERE); mods = [os.path.basename(f)[:-3] for f in sorted(glob.glob('test_*.py'))]
    sys.exit(1 if asyncio.run(run([m for m in mods if not a.files or m[5:] in a.files], a.k)) else 0)
