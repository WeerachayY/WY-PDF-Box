"""Every dialog opens, closes with Esc / a click outside / cancel, and does its job with Enter; keys act on what is selected."""
from lib import opts

DIALOGS = {'ask': "ask('t','n',[{label:'a',value:1,primary:true}])", 'blank': "blankDialog('insert')", 'pictures': "(async()=>{const f=new File([await (await fetch('fx/logo.png')).blob()],'l.png',{type:'image/png'}); return imageDialog([{file:f,w:420,h:300}],'insert')})()", 'keys': 'showKeys()',
    'stamp': 'customStampDialog()', 'real stamp': 'realStampDialog()', 'signature': 'sigDialog()', 'recent': 'showRecentDialog()', 'cross-out': 'crossDialog()', 'safe save': 'safeSaveDialog()', 'split': 'splitDialog()', 'merge': 'mergeDialog()',
    'export': 'exportImagesDialog()', 'password': "askPassword('x.pdf',true)", 'name': 'askUserName()', 'compress': 'openCompress()'}

async def test_every_dialog_closes(a):
    await a.open('A.pdf'); n = "document.querySelectorAll('.dlg').length"
    for name, js in DIALOGS.items():
        for how in ('esc', 'outside', 'cancel'):
            await a.ev(f'void ({js})'); await a.until(f'{n}===1', 5000); await a.wait(60)
            if how == 'esc': await a.pg.keyboard.press('Escape')
            elif how == 'outside': await a.pg.mouse.click(5, 895)
            else:
                b = a.pg.locator('.dlg [data-act=cancel]')
                if not await b.count(): await a.pg.keyboard.press('Escape')
                else: await b.first.click()
            await a.wait(60); assert await a.ev(n) == 0, f'{name} stays open after {how}'
    return f'{len(DIALOGS)} dialogs'

async def test_only_the_top_dialog_gets_keys(a):
    await a.open('A.pdf'); await a.ev('(()=>{ void crossDialog(); })()'); await a.until("!!document.querySelector('.crossPv')"); await a.ev("(()=>{ window.r='open'; ask('บน','',[{label:'ตกลง',value:7,primary:true}]).then(v=>window.r=v); })()")
    await a.pg.keyboard.press('Escape'); await a.wait(60); assert await a.ev("[r, document.querySelectorAll('.dlg').length].join()") == ',1'; await a.pg.keyboard.press('Escape'); await a.wait(60); assert await a.ev("document.querySelectorAll('.dlg').length") == 0

async def test_enter_confirms(a):
    await a.open('A.pdf'); await a.ev("void insertBlank('after')"); await a.pg.wait_for_selector('.dlg #bkCount'); await a.pg.click('.stepper [data-d="1"]'); await a.pg.click('#bkBg [data-v=grid]'); await a.pg.keyboard.press('Enter'); await a.until('pages.length===8'); assert await a.ev('current') == 1
    await a.ev('void askUserName()'); await a.pg.wait_for_selector('.dlg input'); await a.pg.keyboard.type('วีระ'); await a.pg.keyboard.press('Enter'); await a.wait(60); assert await a.ev('userName') == 'วีระ'
    await a.pg.keyboard.press('F1'); await a.pg.wait_for_selector('.dlg .keys'); await a.pg.keyboard.press('Enter'); await a.wait(60); assert await a.pg.locator('.dlg').count() == 0

async def test_compress(a):
    await a.open('A.pdf'); await a.ev("(()=>{ window.out=[]; downloadBytes=(b,n)=>out.push([n,b.length]); void openCompress(); })()"); await a.pg.locator('.dlg .btn', has_text='เล็กที่สุด').click(); await a.until('out.length===1'); assert await a.ev('out[0][0]') == 'A-compressed.pdf'

ADD = '''(()=>{ const p=pages[0]; p.annots.push({type:'text',x:100,y:200,size:20,color:'#000000',font:'sys',bold:false,text:'T'},{type:'shape',kind:'rect',color:'#000000',width:2,x:200,y:180,w:60,h:40},{type:'shape',kind:'line',color:'#000000',width:2,pts:[{x:300,y:180},{x:360,y:220}]}); redrawOverlay(); })()'''
POS = "pages[0].annots.map(a=>a.pts?[a.pts[0].x,a.pts[0].y]:[a.x,a.y])"
async def test_arrow_keys_and_delete(a):
    await a.open('A.pdf'); await a.ev(ADD); k = a.pg.keyboard; p0 = await a.ev(POS)
    for i in range(3):
        await a.ev(f"(()=>{{ setTool('select'); selectSet([pages[0].annots[{i}]]); }})()"); await k.press('ArrowRight'); await k.press('ArrowRight'); await k.press('Shift+ArrowDown'); q = await a.ev(POS); assert q[i] == [p0[i][0]+2, p0[i][1]+10], (i, q)
        assert await a.ev('undoLog.length') == i+1, 'a burst of arrows is one undo step'
    await a.ev("selectSet([...pages[0].annots])"); await k.press('ArrowLeft'); q = await a.ev(POS); assert [x[0] for x in q] == [x[0]+1 for x in p0]
    for _ in range(4): await k.press('Control+z')
    assert await a.ev(POS) == p0
    for i, tool in ((0, 'text'), (1, 'shape'), (2, 'select')):
        await a.ev(f"(()=>{{ setTool('{tool}'); selectSet([pages[0].annots[{i}]]); }})()"); await k.press('Delete'); assert len(await a.annots(0)) == 2, tool; await k.press('Control+z'); assert len(await a.annots(0)) == 3
    await a.ev("(()=>{ setTool('pan'); })()"); await k.press('Delete'); assert len(await a.annots(0)) == 3

async def test_slider_is_one_undo_step(a):
    await a.open('A.pdf'); await a.ev(ADD); await a.ev("(()=>{ setTool('select'); selectSet([pages[0].annots[1]]); for(const v of [4,6,9]){ sizeRange.value=v; sizeRange.dispatchEvent(new Event('input')); } })()"); assert await a.ev('[pages[0].annots[1].width, undoLog.length].join()') == '9,1'
    await a.ev("setColor('#FF0000',false)"); assert await a.ev('undoLog.length') == 2; await a.ev('undo()'); await a.ev('undo()'); assert await a.ev('[pages[0].annots[1].width, pages[0].annots[1].color].join()') == '2,#000000'

async def test_pen_cancelled_by_second_finger(a):
    await a.open('A.pdf'); r = await a.ev('''(()=>{ setTool('pen'); const p=pages[0]; startDraw({clientX:500,clientY:400,pointerId:1,pointerType:'touch'},'pen'); drawing.pts.push({x:90,y:90}); cancelStroke(); return [p.annots.length,p.undo.length,undoLog.length]; })()'''); assert r == [0, 0, 0], r

async def test_right_click_menus(a):
    await a.open('A.pdf'); await a.ev(ADD)
    for (x, y), label, left in (((104, 194), 'ลบข้อความ', 2), ((200, 200), 'ลบรูปทรง', 1)):
        await a.pg.mouse.click(*await a.pt(x, y), button='right'); await a.menu(label); await a.wait(80); assert len(await a.annots(0)) == left, label
    await a.pg.locator('.thumb').nth(2).click(button='right'); await a.menu('หมุนขวา 90°'); await a.wait(200); assert await a.ev('pages[2].rot') == 90
    r = await a.ev('thumbList.children[2].querySelector("canvas").style.aspectRatio.split(" / ").map(Number)'); assert r[0] > r[1], 'the thumbnail turned too'

@opts(fs=True)
async def test_recent_files_dialog(a):
    await a.ev('''(async()=>{ const root=await navigator.storage.getDirectory(); for(const n of ['x.pdf','y.pdf']){ const h=await root.getFileHandle(n,{create:true}); await writeHandle(h, await (await fetch('fx/A.pdf')).blob()); await addRecent(h); } await showRecentDialog(); })()''')
    assert await a.pg.locator('.dlg .rrow').count() == 2; await a.pg.locator('.dlg .rrow .ropen').first.click(); await a.until('tabs.length===1&&pages.length===6'); assert await a.pg.locator('.dlg').count() == 0
    await a.ev('''(async()=>{ const root=await navigator.storage.getDirectory(), h=(await getRecent()).find(r=>r.name==='x.pdf').handle; await root.removeEntry('x.pdf'); await openHandle(h); })()'''); assert await a.ev("getRecent().then(l=>l.map(r=>r.name).join())") == 'y.pdf', 'a file that is gone leaves the list'

@opts(fs=True)
async def test_save_over_the_file_with_backup(a):
    r = await a.ev('''(async()=>{ const root=await navigator.storage.getDirectory(), h=await root.getFileHandle('job.pdf',{create:true}); await writeHandle(h, await (await fetch('fx/A.pdf')).blob()); h.queryPermission=async()=>'granted'; const n0=(await h.getFile()).size;
      await openDocument(await h.getFile(), h); pushUndo(pages[0]); pages[0].annots.push({type:'pen',color:'#FF0000',width:4,pts:[{x:60,y:240},{x:360,y:240}]}); const ok=await saveDoc(); const f=await h.getFile(), b=await listBackups(await backupDir());
      await openDocument(f,null,'again.pdf'); return [ok, f.size!==n0, b.length, (await b[0].fh.getFile()).size===n0, pages[0].annots.length, tabs[0].dirty]; })()'''); assert r == [True, True, 1, True, 1, False], r
