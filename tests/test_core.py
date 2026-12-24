"""The everyday flows: open, draw, select, undo, rotate, find, zoom, print pictures, save and open again."""
import io, pypdf
from PIL import Image, ImageChops
from lib import opts

async def test_draw_every_kind_save_reopen(a):
    await a.open('A.pdf'); k = a.pg.keyboard
    await k.press('p'); await a.drag((80, 200), (200, 240)); await k.press('h'); await a.drag((80, 260), (250, 260))
    for i, kind in enumerate(['rect', 'ellipse', 'cloud', 'line', 'arrow']):
        await a.ev(f"(()=>{{ setTool('shape'); shapeKind='{kind}'; selShape=null; }})()"); await a.drag((300, 60+i*62), (420, 100+i*62)); await a.ev('selectSet([])')
    await k.press('t'); await a.click(80, 320); await a.wait(80); await k.type('ทดสอบ Text 12'); await k.press('Enter')
    await a.ev("(()=>{ setTool('select'); const p=pages[0]; p.annots.push({type:'mark',kind:'hl',color:'#FDE047',quads:[[60,190,200,190,200,204,60,204]],text:'x'}); })()")
    kinds = await a.annots(); assert sorted(kinds) == sorted(['pen', 'hl']+['shape']*5+['text', 'mark']), kinds
    p = await a.save('core.pdf'); an = [x.get_object() for x in pypdf.PdfReader(p).pages[0]['/Annots']]
    assert sorted(str(x['/Subtype']) for x in an) == sorted(['/Ink', '/Ink', '/Square', '/Circle', '/Square', '/Line', '/Line', '/FreeText', '/Highlight'])
    before = await a.ev('JSON.stringify(pages[0].annots.map(a=>[a.type,a.kind,a.color,a.text]).sort())'); await a.open(p)
    assert await a.ev('JSON.stringify(pages[0].annots.map(a=>[a.type,a.kind,a.color,a.text]).sort())') == before
    assert await a.ev('outlineNodes&&pages[0].src.pdf.getOutline().then(o=>o.length)') == 6, 'bookmarks kept'

async def test_undo_redo_all_kinds(a):
    await a.open('A.pdf'); S = 'JSON.stringify([pages.map(p=>[p.srcIndex,p.rot,p.annots])],(k,v)=>typeof v==="number"?Math.round(v*1e6)/1e6:v)'; s = [await a.ev(S)]
    await a.pg.keyboard.press('p'); await a.drag((80, 200), (200, 240)); s.append(await a.ev(S))
    await a.ev('rotate([pages[0]],true)'); s.append(await a.ev(S)); await a.ev('movePage(0,2)'); s.append(await a.ev(S))
    await a.ev("applyCross(pages[1],{x:80,y:80,w:300,h:190},{...crossOpts,purpose:'x'},null)&&0"); s.append(await a.ev(S))
    for x in reversed(s[:-1]): await a.ev('undo()'); assert await a.ev(S) == x
    for x in s[1:]: await a.ev('redo()'); assert await a.ev(S) == x
    assert await a.ev('thumbList.children.length') == 6

async def test_group_move_scale_edit(a):
    await a.open('A.pdf'); await a.ev("(()=>{ setTool('select'); fitTo('page'); applyCross(pages[0],{x:80,y:80,w:300,h:190},{...crossOpts,purpose:'สมัครงาน',name:'ทดสอบ'},null); })()"); await a.wait(500); n = len(await a.annots())
    m = await a.ev('(()=>{const s=pages[0].annots[0].pts; return [(s[0].x+s[1].x)/2,(s[0].y+s[1].y)/2]})()'); await a.click(*m); assert await a.ev('liveMulti().length') == n
    geo = 'pages[0].annots.map(a=>a.pts?a.pts[0].x:a.x)'; g0 = await a.ev(geo); await a.drag(m, (m[0]+40, m[1]+20)); g1 = await a.ev(geo); assert all(abs(y-x-40) < 1 for x, y in zip(g0, g1)), (g0, g1)
    b = await a.ev('(()=>{const b=multiBox(liveMulti()); return [b.x,b.y,b.w,b.h]})()'); s0 = await a.ev("pages[0].annots.filter(a=>a.type==='text').map(a=>a.size)")
    await a.drag((b[0]+b[2], b[1]+b[3]), (b[0]+b[2]*.6, b[1]+b[3]*.6)); s1 = await a.ev("pages[0].annots.filter(a=>a.type==='text').map(a=>a.size)"); assert all(.55 < y/x < .68 for x, y in zip(s0, s1)), (s0, s1)
    await a.pg.keyboard.press('Control+Shift+G'); assert await a.ev('pages[0].annots.some(a=>a.g)') is False; await a.pg.keyboard.press('Control+g'); assert await a.ev('isGrouped(liveMulti())')
    p = await a.save('group.pdf'); an = [x.get_object() for x in pypdf.PdfReader(p).pages[0]['/Annots']]; assert sum('/IRT' in x for x in an) == n-1
    await a.pg.keyboard.press('Delete'); assert await a.annots() == []; await a.pg.keyboard.press('Control+z'); assert len(await a.annots()) == n

async def test_zoom_numbers_and_exact_pixels(a):
    await a.open('A.pdf'); await a.pg.keyboard.press('Control+1'); await a.wait(600); w = await a.ev('pdfCv.getBoundingClientRect().width'); assert abs(w-793.7) < 1.5, w
    await a.pg.click('#zoomPct'); await a.pg.keyboard.type('202.7'); await a.pg.keyboard.press('Enter'); await a.wait(1000); assert await a.ev('zoomPct.value') == '202.7%'
    r = await a.ev('(()=>{const r=pdfCv.getBoundingClientRect(), v=viewerEl.getBoundingClientRect(); return [r.left,r.top,v.top,v.left]})()'); shot = Image.open(io.BytesIO(await a.pg.screenshot())).convert('RGB')
    import base64; bmp = Image.open(io.BytesIO(base64.b64decode((await a.ev('pdfCv.toDataURL()')).split(',')[1]))).convert('RGB'); best = 1
    for L in {int(r[0]), int(r[0])+1}:
        for T in {int(r[1]), int(r[1])+1}:
            x, y = max(L, int(r[3])+2), max(T, int(r[2])+2); W, H = 800, 400
            d = ImageChops.difference(shot.crop((x, y, x+W, y+H)), bmp.crop((x-L, y-T, x-L+W, y-T+H))).convert('L').histogram(); best = min(best, sum(d[8:])/(W*H))
    assert best == 0, f'{best:.2%} of the pixels were resampled'

async def test_find_select_highlight(a):
    await a.open('A.pdf'); await a.pg.keyboard.press('Control+f'); await a.pg.keyboard.type('page 4 line 7'); await a.until('findState.hits.length===1&&current===3'); await a.pg.keyboard.press('Escape')
    await a.ev('goToPage(0)'); await a.wait(400); await a.pg.keyboard.press('s'); await a.drag((62, 188), (200, 188)); assert 'A page 1' in await a.ev('selectedText()')
    await a.ev("markSelection('hl')"); assert await a.annots() == ['mark']

async def test_forms_links_values_saved(a):
    await a.open('form.pdf'); await a.ev("(()=>{ const d=pages[0].src; setFieldValue(d,'nm','สวัสดี'); setFieldValue(d,'ok',true); })()")
    f = pypdf.PdfReader(await a.save('form_out.pdf')).get_fields(); assert f['nm']['/V'] == 'สวัสดี' and str(f['ok']['/V']) != '/Off', f

async def test_merge_split_selected(a):
    await a.open('A.pdf', 'B.pdf'); await a.ev("(()=>{ activateTab(tabs[0]); insertFromTab(tabs[1],'after'); })()"); await a.wait(300); assert await a.ev('pages.length') == 12 and await a.ev('docs.length') == 2
    r = pypdf.PdfReader(await a.save('merge.pdf')); assert [p.extract_text()[:2] for p in r.pages][:3] == ['A1', 'B1', 'B2'] and len(r.pages) == 12
    await a.ev("(()=>{window.out=[]; canDir; downloadBlob=(b,n)=>out.push(n); void splitDialog();})()"); await a.pg.wait_for_selector('.dlg [data-act=ok]')

async def test_safe_save_is_pictures_only(a):
    await a.open('A.pdf'); await a.ev("applyCross(pages[0],{x:80,y:80,w:300,h:190},{...crossOpts,purpose:'x'},null)&&0"); r = pypdf.PdfReader(await a.save('safe.pdf', "rasterPdf(pages,100,.9,'x')"))
    assert len(r.pages) == 6 and all(not p.get('/Annots') and not p.extract_text().strip() and len(p['/Resources']['/XObject']) == 1 for p in r.pages) and '/Outlines' not in r.trailer['/Root'] and '/OCProperties' not in r.trailer['/Root']

async def test_tabs_keep_their_own_state(a):
    await a.open('A.pdf'); await a.ev('goToPage(3)'); await a.wait(300); await a.open('B.pdf'); await a.ev('activateTab(tabs[0])'); await a.wait(300); assert await a.ev('[current,pages.length,$("fname").textContent].join()') == '3,6,A.pdf'
    await a.ev('closeTab(tabs[0])'); await a.wait(200); assert await a.ev('[tabs.length,$("fname").textContent].join()') == '1,B.pdf'; await a.ev('closeTab(tabs[0])'); assert await a.ev('[tabs.length,$("btnSave").disabled].join()') == '0,true'

@opts(w=1280, h=760)
async def test_toolbar_fits_1280(a):
    await a.open('A.pdf'); assert await a.ev('(()=>{const t=document.querySelector(".toolbar"); return t.scrollWidth<=t.clientWidth})()')

@opts(w=412, h=860, touch=True)
async def test_phone_picture_button(a):
    await a.open('A.pdf'); await a.pg.locator('#btnImage').scroll_into_view_if_needed(); await a.pg.locator('#btnImage').tap(); await a.pg.wait_for_selector('.menu')
    async with a.pg.expect_file_chooser() as fc: await a.pg.locator('.menu button', has_text='แปะรูปจากเครื่อง').tap()
    await (await fc.value).set_files('build/fx/stamp_photo.jpg'); await a.pg.wait_for_selector('.dlg #imDest'); await a.pg.locator('.dlg [data-act=ok]').tap(); await a.until('pages[0].annots.length===1')
