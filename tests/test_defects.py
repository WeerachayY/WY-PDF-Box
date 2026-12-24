"""One test per defect found in the December 2026 audit, so none of them comes back."""
import pypdf
from lib import opts, OUT

PEN = "{type:'pen',color:'#FF0000',width:4,pts:[{x:60,y:240},{x:360,y:240}]}"
RESAVE = '''async bytes=>{ const d=await PDFLib.PDFDocument.load(bytes,{updateMetadata:false}); %s return d.save(); }'''   # another program writing the file again

async def titles(a, js):
    """first word on each page of a PDF the app made ("A1", "B2"…): from its text, or by comparing pictures for picture-only files"""
    return await a.ev('''(async()=>{ const pdf=await pdfjsLib.getDocument({data:await (%s)}).promise, out=[];
        const pic=async pg=>{ const v=pg.getViewport({scale:1}), c=document.createElement('canvas'); c.width=48; c.height=48; const x=c.getContext('2d'); x.fillStyle='#fff'; x.fillRect(0,0,48,48);
          const f=document.createElement('canvas'); f.width=v.width; f.height=v.height; await pg.render({canvasContext:f.getContext('2d'),viewport:v}).promise; x.drawImage(f,0,0,48,48); return x.getImageData(0,0,48,48).data; };
        const refs=[]; for(const t of tabs) for(const d of t.docs) for(let i=1;i<=Math.min(6,d.pdf.numPages);i++){ const g=await d.pdf.getPage(i); refs.push([(await g.getTextContent()).items[0].str, await pic(g)]); }
        for(let i=1;i<=pdf.numPages;i++){ const g=await pdf.getPage(i), t=(await g.getTextContent()).items[0]; if(t){ out.push(t.str); continue; }
          const p=await pic(g); let best=null, bd=1e12; for(const [n,q] of refs){ let s=0; for(let k=0;k<p.length;k+=4) s+=(p[k]-q[k])**2; if(s<bd){ bd=s; best=n; } } out.push(best); }
        return out; })()''' % js)

# 1 — another tab in front while a job runs
async def test_01_tab_switch_safe_save(a):
    await a.open('A.pdf'); await a.open('B.pdf')
    got = await titles(a, '''(async()=>{ await activateTab(tabs[0]); const j=rasterPdf(pages,50,.8,'x'); await new Promise(r=>setTimeout(r,40)); await activateTab(tabs[1]); return j; })()''')
    assert got == ['A1', 'A2', 'A3', 'A4', 'A5', 'A6'], got

async def test_01_tab_switch_normal_save(a):
    await a.open('A.pdf'); await a.open('B.pdf')
    r = await a.ev('''(async()=>{ await activateTab(tabs[0]); pages.forEach(p=>p.annots.push({type:'shape',kind:'rect',color:'#FF0000',width:2,x:100,y:100,w:200,h:80}));
      const j=buildPdf(pages); activateTab(tabs[1]); const d=await PDFLib.PDFDocument.load(await j);
      return d.getPages().map(p=>p.node.Annots().lookup(0).lookup(PN('Rect')).asArray().map(x=>Math.round(x.asNumber())).join()); })()''')
    assert len(set(r)) == 1 and r[0] == '98,660,302,744', r

async def test_01_tab_switch_insert(a):
    await a.open('A.pdf'); await a.open('B.pdf')
    r = await a.ev('''(async()=>{ await activateTab(tabs[0]); const f=n=>fetch('fx/'+n).then(r=>r.blob()).then(b=>new File([b],n,{type:'application/pdf'})); const j=insertFilesAt([await f('long.pdf')],'end');
      await new Promise(r=>setTimeout(r,40)); await activateTab(tabs[1]); await j; const now=[tabs[1].name, pages.length, thumbList.children.length]; await activateTab(tabs[0]);
      return {now, A:[pages.length, thumbList.children.length, slots.length, current], dirty:tabs.map(t=>t.dirty)}; })()''')
    assert r['now'] == ['B.pdf', 6, 6] and r['A'] == [306, 306, 306, 6] and r['dirty'] == [True, False], r
    assert (await titles(a, 'buildPdf(pages.slice(4,8))')) == ['A5', 'A6', 'L1', 'L2']
    await a.ev('undo()'); await a.wait(200); assert await a.ev('pages.length') == 6

async def test_01_two_inserts_at_once(a):
    await a.open('A.pdf')
    await a.ev('''(async()=>{ const f=n=>fetch('fx/'+n).then(r=>r.blob()).then(b=>new File([b],n,{type:'application/pdf'})); const x=await f('long.pdf'), y=await f('B.pdf'); await Promise.all([insertFilesAt([x],'end'),insertFilesAt([y],'end')]); })()''')
    r = await a.ev('''Promise.all(pages.map(async p=>(await (await p.src.pdf.getPage(p.srcIndex+1)).getTextContent()).items[0].str[0]))''')
    assert ''.join(r) in ('A'*6+'B'*6+'L'*300, 'A'*6+'L'*300+'B'*6), ''.join(r)[:20]

# 2 — the app left open past midnight
async def test_02_date_after_midnight(a):
    NEXT = '''(()=>{ const D=Date, off=%d*864e5; window.Date=class extends D{ constructor(...x){ if(x.length) super(...x); else super(D.now()+off); } static now(){ return D.now()+off; } }; })()'''
    day = "(()=>{const f=(m)=>new Date().toLocaleDateString('th-TH',{day:'numeric',month:m,year:'numeric'}); return [f('short'),f('long')]})()"
    first = await a.ev(day); assert await a.ev('[thaiDate(),thaiDateLong()]') == first
    await a.ev(NEXT % 1); nxt = await a.ev(day); assert nxt != first and await a.ev('[thaiDate(),thaiDateLong()]') == nxt, 'date did not move on'
    r = await a.ev('''(()=>{ const w=dateControl('stamp'); const b=w.querySelectorAll('.dcBtn'); b[0].click(); b[0].click(); const two=thaiDate(), warn=!w.querySelector('.dcWarn').hidden; b[1].click(); b[1].click(); return {two, warn, back:thaiDate(), kept:workDate.stamp}; })()''')
    assert r['warn'] and r['two'] != nxt[0] and r['back'] == nxt[0] and r['kept'] is None, r

# 3 — files dropped on a thumbnail
async def test_03_drop_file_on_thumbnail(a):
    await a.open('A.pdf')
    await a.ev('''(async()=>{ const f=async n=>new File([await (await fetch('fx/'+n)).blob()],n,{type:'application/pdf'}); const dt=new DataTransfer(); dt.items.add(await f('B.pdf')); dt.items.add(await f('form.pdf'));
      thumbList.children[3].dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt})); })()''')
    await a.pg.locator('.dlg .btn', has_text='ต่อท้ายไฟล์').click(); await a.until('pages.length===13')
    assert await a.ev('pages.map(p=>p.srcIndex+1).slice(0,6).join()') == '1,2,3,4,5,6'
    await a.ev('''(()=>{ const dt=new DataTransfer(); thumbList.children[0].dispatchEvent(new DragEvent('dragstart',{dataTransfer:dt})); thumbList.children[2].dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt})); })()''')
    assert await a.ev('pages.map(p=>p.srcIndex+1).slice(0,4).join()') == '2,3,1,4', 'dragging a thumbnail still reorders'

# 4 — a file saved again by another program keeps showing its stamps
async def marked(a):
    await a.open('A.pdf'); await a.ev('useStamp(STAMPS[0])'); await a.until('!!placing'); await a.ev(f"(()=>{{ placeAt(pages[0],{{x:200,y:300}}); pages[0].annots.push({PEN}); }})()")
async def test_04_stamp_after_resave(a):
    await marked(a); before = await a.ev('(()=>{const s=imgStore.get(pages[0].annots[0].id); return [s.w,s.h]})()')
    p = await a.save('d04.pdf', '('+RESAVE % '''for(const [,o] of d.context.enumerateIndirectObjects()) if(o instanceof PDFLib.PDFRawStream&&o.dict.lookup(PN('Subtype'))===PN('Image')) o.dict.set(PN('Filter'),d.context.obj([o.dict.lookup(PN('Filter'))]));'''+')(await buildPdf(pages))')
    await a.open(p); assert await a.annots(0) == ['img', 'pen'], await a.annots(0)
    r = await a.ev('''(()=>{const s=imgStore.get(pages[0].annots[0].id), c=document.createElement('canvas'); c.width=s.w; c.height=s.h; const x=c.getContext('2d'); x.drawImage(s.bm,0,0); const d=x.getImageData(0,0,s.w,s.h).data; let clear=0,ink=0; for(let i=0;i<d.length;i+=4){ if(d[i+3]<10) clear++; else if(d[i+1]>d[i]) ink++; } return [s.w,s.h,clear>s.w*s.h*.4,ink>500]})()''')
    assert r == before+[True, True], (before, r)
async def test_04_unreadable_mark_stays_visible(a):
    await marked(a)
    p = await a.save('d04b.pdf', '('+RESAVE % '''const an=d.getPage(0).node.Annots(); an.lookup(0).set(PN('WYData'),PDFLib.PDFString.of('broken'));'''+')(await buildPdf(pages))')
    await a.open(p); assert await a.annots(0) == [] and 'ดูได้แต่แก้ไขไม่ได้' in await a.toast()
    green = await a.ev('''renderPagePicture(pages[0],72,'png').then(async r=>{ const b=await createImageBitmap(new Blob([r.data])), c=document.createElement('canvas'); c.width=b.width; c.height=b.height; const x=c.getContext('2d'); x.drawImage(b,0,0); const d=x.getImageData(0,0,c.width,c.height).data; let g=0,q=0; for(let i=0;i<d.length;i+=4){ if(d[i+1]>d[i]+40) g++; if(d[i]>d[i+1]+120) q++; } return [g,q]; })''')
    assert green[0] > 200 and green[1] > 200, f'stamp and stroke must still be drawn {green}'
    assert len(pypdf.PdfReader(await a.save('d04c.pdf')).pages[0]['/Annots']) == 2

# 5 — edits made while a save is running
async def test_05_edit_during_save(a):
    await a.open('long.pdf'); await a.ev('downloadBlob=()=>{}')
    r = await a.ev(f'''(async()=>{{ pushUndo(pages[0]); pages[0].annots.push({PEN}); const j=saveDoc(); await new Promise(r=>setTimeout(r,30)); pushUndo(pages[1]); pages[1].annots.push({PEN}); await j; const one=activeTab.dirty; await saveDoc(); return [one, activeTab.dirty]; }})()''')
    assert r == [True, False], r

# 6 — copies that leave with a removable cross-out
async def test_06_cross_out_reminder(a):
    await a.open('A.pdf'); await a.ev('''(()=>{ applyCross(pages[1],{x:80,y:80,w:300,h:190},{...crossOpts,purpose:'สมัครงาน'},null); window.saved=[]; downloadBytes=(b,n)=>saved.push(n); selected.add(pages[1]); activeTab.crossOk=true; })()''')
    await a.ev('void saveSelectedPages()'); await a.pg.locator('.dlg .btn', has_text='บันทึกแบบปลอดภัยแทน').click()
    assert await a.pg.locator('.dlg [data-k=range]').input_value() == '2'; await a.pg.click('.dlg [data-act=ok]'); await a.until('saved.length===1')
    assert await a.ev('saved') == ['A-ปลอดภัย.pdf']
    await a.ev('(()=>{selected.clear(); selected.add(pages[3]); void saveSelectedPages();})()'); await a.until('saved.length===2'); assert await a.pg.locator('.dlg').count() == 0, 'pages without a cross-out: no question'
    await a.ev('void splitDialog()'); await a.pg.click('.dlg [data-act=ok]'); await a.pg.locator('.dlg .btn', has_text='บันทึกแบบปลอดภัยแทน').wait_for()

# 7 — Chinese / Japanese text without embedded fonts
async def test_07_cjk_text(a):
    await a.open('cjk.pdf')
    r = await a.ev('''renderPagePicture(pages[0],72,'png').then(async r=>{ const b=await createImageBitmap(new Blob([r.data])), c=document.createElement('canvas'); c.width=b.width; c.height=b.height; const x=c.getContext('2d'); x.drawImage(b,0,0); const n=y=>{ const d=x.getImageData(50,y,260,50).data; let k=0; for(let i=0;i<d.length;i+=4) if(d[i]<120) k++; return k; }; return [n(105),n(205)]; })''')
    assert min(r) > 300, f'dark pixels in the two lines: {r}'
    assert '锅炉' in await a.ev('pageText(pages[0]).then(L=>textOfRange(L,0,L.units.length))')

# 8 — a signature photographed on greyish paper
async def test_08_signature_photo(a):
    await a.open('A.pdf'); await a.ev('sigDialog()')
    async with a.pg.expect_file_chooser() as fc: await a.pg.click('.dlg [data-act=import]')
    await (await fc.value).set_files('build/fx/sig_photo.jpg'); await a.until('!document.querySelector(".dlg [data-act=ok]").disabled')
    pct = await a.ev('''(()=>{ const c=document.querySelector('.dlg .sigPad'), d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>10) n++; return n/(c.width*c.height)*100; })()''')
    assert .3 < pct < 8, f'{pct:.1f}% of the box covered'; return f'{pct:.1f}% covered'

# 9 — text typed on one page, "next page" tapped
@opts(w=1024, h=768, touch=True)
async def test_09_typed_text_stays_on_its_page(a):
    await a.open('A.pdf'); await a.ev('setTool("text")'); await a.pg.touchscreen.tap(*await a.pt(120, 160)); await a.wait(150); await a.pg.keyboard.type('NOTE')
    await a.pg.locator('#pgNext').tap(); await a.wait(400); assert await a.ev('[current, ...pages.map(p=>p.annots.length)].join()') == '1,1,0,0,0,0,0'

# 10 — Ctrl+S twice
async def test_10_save_twice(a):
    await a.open('long.pdf'); r = await a.ev('''(async()=>{ let n=0; downloadBlob=()=>n++; const x=saveDoc(), y=saveDoc(); await new Promise(r=>setTimeout(r,0)); const during=$('btnSave').textContent.trim(); const res=await Promise.all([x,y]); return [during, res.join(), n, $('btnSave').textContent.trim(), $('btnSave').disabled]; })()''')
    assert r == ['กำลังบันทึก…', 'true,false', 1, 'บันทึก', False], r

# 11 — colour and size of a text picked with the select tool
async def test_11_style_of_selected_text(a):
    await a.open('A.pdf'); await a.ev("(()=>{ pages[0].annots.push({type:'text',x:80,y:120,size:20,color:'#000000',font:'sys',bold:false,text:'HELLO'}); setTool('select'); redrawOverlay(); })()")
    await a.click(100, 114); await a.ev("setColor('#FF0000',false)"); size0 = await a.ev('sizes.text')
    await a.ev("(()=>{ sizeRange.value=30; sizeRange.dispatchEvent(new Event('input')); })()")
    r = await a.ev('[pages[0].annots[0].color, pages[0].annots[0].size, sizes.text, $("sizeVal").textContent]'); assert r == ['#FF0000', 30, size0, '30 pt'], r
    await a.click(560, 40); assert await a.ev('$("sizeBox").classList.contains("off")')

# 12 — a picture pasted while a group is selected
async def test_12_paste_with_group_selected(a):
    await a.open('A.pdf'); await a.ev("(()=>{ const l=applyCross(pages[0],{x:80,y:80,w:300,h:190},{...crossOpts,purpose:'x'},null); setTool('select'); selectSet(l); })()"); n = len(await a.annots())
    await a.ev("(async()=>placeImagesOnPage([new File([await (await fetch('fx/logo.png')).blob()],'logo.png',{type:'image/png'})]))()"); assert len(await a.annots()) == n+1
    await a.pg.keyboard.press('Delete'); r = await a.annots(); assert len(r) == n and 'img' not in r, r

# 13 — the caret in a form field
async def test_13_caret_in_form_field(a):
    await a.open('form.pdf'); await a.ev('(()=>{setTool("pan"); zoomTo(1.5);})()'); await a.wait(500); await a.click(80, 130); await a.wait(150); await a.ev('void(window.box=fieldEd.el)')
    await a.click(85, 130); await a.wait(200); r = await a.ev('[fieldEd?.el===box, box.selectionStart===box.selectionEnd]'); assert r == [True, True], r
    await a.pg.keyboard.press('End'); await a.pg.keyboard.type('!'); await a.click(300, 500); await a.wait(150); assert await a.ev("pages[0].src.formVals.get('nm')") == 'hello world!'

# 14 — no room for the backup
@opts(fs=True)
async def test_14_save_without_backup_room(a):
    await a.open('A.pdf'); r = await a.ev('''(async()=>{ let n=0; activeTab.handle={name:'A.pdf',queryPermission:async()=>'granted',isSameEntry:async()=>false,getFile:async()=>new File(['x'],'A.pdf'),createWritable:async()=>({write:async()=>{n++},close:async()=>{}})};
      Object.defineProperty(navigator.storage,'getDirectory',{value:async()=>{ throw new DOMException('full','QuotaExceededError'); }}); return [await saveDoc(), n, $('toast').textContent]; })()''')
    assert r[0] and r[1] == 1 and 'บันทึกแล้ว' in r[2] and 'สำรองไฟล์เดิมไม่ได้' in r[2], r

# 15 — the 13th stamp, and a full list
async def test_15_stamps_are_not_dropped(a):
    r = await a.ev('''(async()=>{ for(let i=1;i<=40;i++) await saveCustomStamps([{th:'ตรา '+i,en:'',c:'#15803D'},...customStamps()]); return [customStamps().length, customStamps().some(s=>s.th==='ตรา 1'), stampRoom('ใหม่'), stampRoom('ตรา 3')]; })()'''); assert r == [40, True, False, True], r
    await a.open('A.pdf'); await a.pg.click('#btnStamp'); await a.pg.wait_for_selector('.menu'); r = await a.ev('(()=>{const m=document.querySelector(".menu"), b=m.getBoundingClientRect(); return [b.top>=0&&b.bottom<=innerHeight, m.scrollHeight>m.clientHeight]})()'); assert r == [True, True], f'a long menu stays on screen and scrolls {r}'

# also found
async def test_layers_do_not_pile_up(a):
    await a.open('A.pdf'); await a.ev(f'void pages[0].annots.push({PEN})')
    for i in range(3):
        p = await a.save(f'layer{i}.pdf'); r = pypdf.PdfReader(p).trailer['/Root']['/OCProperties']['/OCGs']; assert len(r) == 1, f'save {i+1}: {len(r)} layers'
        await a.open(p); assert await a.annots(0) == ['pen']
async def test_broken_file_leaves_nothing(a):
    r = await a.ev("(async()=>{ const n=document.querySelectorAll('.stage').length; for(let i=0;i<3;i++) await openDocument(new File([new Uint8Array([1,2,3])],'bad.pdf',{type:'application/pdf'})); return document.querySelectorAll('.stage').length-n; })()"); assert r == 0, r
async def test_unwritten_mark_is_reported(a):
    await a.open('A.pdf'); await a.ev("(()=>{ downloadBlob=()=>{}; pushUndo(pages[0]); pages[0].annots.push({type:'img',id:'gone',x:10,y:10,w:50,h:50,rot:0}); })()"); assert await a.ev('saveDoc()') and '1 ชิ้น' in await a.toast() and await a.ev('activeTab.dirty')
