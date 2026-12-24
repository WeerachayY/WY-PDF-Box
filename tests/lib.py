import base64, io, os
HERE = os.path.dirname(os.path.abspath(__file__)); BUILD = os.path.join(HERE, 'build'); OUT = os.path.join(HERE, 'out')
BASE = ''                                       # set by run.py

def opts(**k):
    """page options of a test: w, h, touch=True (tablet), fs=True (File System Access API on)"""
    def deco(f): f.opts = k; return f
    return deco

class App:
    """the app open in a browser page, plus shorthand for using it"""
    def __init__(self, pg): self.pg = pg; self.errors = []
    async def ev(self, js, arg=None): return await (self.pg.evaluate(js, arg) if arg is not None else self.pg.evaluate(js))
    async def wait(self, ms): await self.pg.wait_for_timeout(ms)
    async def until(self, js, timeout=20000): await self.pg.wait_for_function(js, timeout=timeout)
    async def open(self, *names):
        n = await self.ev('tabs.length')
        await self.pg.set_input_files('#fileIn', [x if os.path.isabs(x) else os.path.join(BUILD, 'fx', x) for x in names])
        await self.until(f'tabs.length==={n+len(names)} && pdfCv.width>1'); await self.wait(350)
    async def pt(self, x, y):
        l, t, z = await self.ev('(()=>{const r=ovCv.getBoundingClientRect(); return [r.left,r.top,zoom]})()'); return l+x*z, t+y*z
    async def click(self, x, y, **k): await self.pg.mouse.click(*await self.pt(x, y), **k)
    async def drag(self, a, b, steps=8):
        await self.pg.mouse.move(*await self.pt(*a)); await self.pg.mouse.down(); await self.pg.mouse.move(*await self.pt(*b), steps=steps); await self.pg.mouse.up(); await self.wait(80)
    async def menu(self, label): await self.pg.locator('.menu button', has_text=label).first.click()
    async def annots(self, page='current'): return await self.ev(f'pages[{page}].annots.map(a=>a.type)')
    async def save(self, name, js='buildPdf(pages)'):
        """what the app would write, as a file in out/"""
        path = os.path.join(OUT, name); data = await self.ev(f'(async()=>b64(await ({js})))()')
        with open(path, 'wb') as f: f.write(base64.b64decode(data))
        return path
    async def toast(self): return await self.ev('$("toast").textContent')
    async def shot(self, name, **k): await self.pg.screenshot(path=os.path.join(OUT, name), **k)
    async def fresh_tab(self): await self.ev('tabs.forEach(t=>t.dirty=false)')
