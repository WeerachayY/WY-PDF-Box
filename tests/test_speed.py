"""Speed and memory: limits are generous (the test machine is slow), the point is that work done does not grow."""
from lib import opts

COUNT = '''(()=>{ window.n={sheet:0}; const f=pageCanvas; pageCanvas=async(...a)=>{ n.sheet++; return f(...a); }; })()'''

async def test_first_page_before_thumbnails(a):
    t = await a.ev('''(async()=>{ const f=new File([await (await fetch('fx/long.pdf')).blob()],'long.pdf',{type:'application/pdf'}), t=performance.now(); await openDocument(f); return performance.now()-t; })()''')
    await a.wait(1200); r = await a.ev('[...thumbList.querySelectorAll("canvas")].filter(c=>c.width).length'); assert 3 < r < 30, f'{r} of 300 thumbnails hold a picture'
    h = await a.ev('[thumbList.scrollHeight, thumbList.children[200].offsetHeight, thumbList.children[0].offsetHeight]'); assert h[1] == h[2] and h[0] > 300*h[1], 'every thumbnail has its place'
    await a.ev('goToPage(200)'); await a.until('thumbList.children[200].querySelector("canvas").width>0'); assert await a.ev('thumbList.children[0].querySelector("canvas").width') == 0; return f'first page after {t:.0f} ms'

async def test_big_drawing_set_opens(a):
    t = await a.ev('''(async()=>{ const f=new File([await (await fetch('fx/set20.pdf')).blob()],'set20.pdf',{type:'application/pdf'}), t=performance.now(); await openDocument(f); return performance.now()-t; })()'''); return f'20 A1 sheets: first page after {t:.0f} ms'

async def test_stroke_does_not_redraw_the_sheet(a):
    await a.open('heavy.pdf'); await a.wait(2500); await a.ev(COUNT); await a.pg.keyboard.press('p'); await a.drag((200, 200), (500, 420), 20)
    await a.wait(700); assert await a.ev('n.sheet') == 0, 'a pen stroke drew the whole sheet again'
    red = 'c=>{ const d=c.getContext("2d").getImageData(0,0,c.width,c.height).data; let k=0; for(let i=0;i<d.length;i+=4) if(d[i+3]>100&&d[i]>150&&d[i+1]<60) k++; return k; }'
    await a.ev("(()=>{ pages[0].annots[0].color='#FF0000'; pages[0].annots[0].width=14; redrawOverlay(); refreshThumbCanvas(0); })()"); await a.wait(500)
    assert await a.ev(f'({red})(thumbList.querySelector("canvas"))') >= 1 and await a.ev(f'({red})(imgCv)') > 500, 'the stroke shows on the page and on the thumbnail'
    t = await a.ev('''(()=>{ const t=performance.now(); redrawOverlay(); octx.getImageData(0,0,1,1); clearTimeout(sharpT); sharpBox=null; sharpenOverlay(); ictx.getImageData(0,0,1,1); return performance.now()-t; })()'''); return f'after a stroke on A1: {t:.0f} ms'

async def test_move_page_reuses_thumbnails(a):
    await a.open('set20.pdf'); await a.until('[...thumbNear].every(e=>e._drawn)&&!thumbsBusy', 60000); await a.ev(COUNT); await a.ev('movePage(1,2)'); await a.until('!thumbsBusy&&!frontBusy', 60000); await a.wait(300); n = await a.ev('n.sheet'); assert n <= 4, f'{n} sheets drawn again'

@opts(w=1600, h=950)
async def test_stroke_looks_the_same_while_drawing_and_after(a):
    await a.open('A.pdf'); await a.ev("(()=>{ fitTo('page'); setColor('#FF0000',false); sizes.pen=6; sizes.hl=20; pages[0].annots.push({type:'text',x:80,y:320,size:30,color:'#0000FF',font:'sys',bold:true,text:'BACK'}); redrawOverlay(); })()"); await a.wait(600)
    sig = '''(cv=>{ const c=document.createElement('canvas'); c.width=90; c.height=120; const x=c.getContext('2d'); x.fillStyle='#fff'; x.fillRect(0,0,90,120); x.drawImage(cv,0,0,90,120); return [...x.getImageData(0,0,90,120).data]; })'''
    for key, layer in (('p', 'imgCv'), ('h', 'ovCv')):
        await a.pg.keyboard.press(key); await a.pg.mouse.move(*await a.pt(70, 300)); await a.pg.mouse.down()
        for i in range(20): await a.pg.mouse.move(*await a.pt(70+i*9, 300+(25 if i % 2 else -10)))
        live = await a.ev(f'{sig}({layer})'); full = await a.ev(f'(()=>{{ redrawOverlay(); return {sig}({layer}); }})()'); await a.pg.mouse.up(); d = [abs(x-y) for x, y in zip(live, full)]; off = sum(x > 12 for x in d)/len(d); assert min(live) < 200 and off < .003 and max(d) < 80, f'{key}: {off:.2%} of the pixels differ, up to {max(d)}'   # edges where two pieces meet; redrawn when the stroke ends

async def test_no_layers_kept_when_page_is_clean(a):
    await a.open('heavy.pdf'); await a.ev('zoomTo(2*PT)'); await a.wait(2500); assert await a.ev('[ovCv.width,imgCv.width].join()') == '1,1' and await a.ev('pdfCv.width') > 6000
    await a.pg.keyboard.press('p'); v = await a.ev('(()=>{const c=visibleCenter(); return [c.x,c.y]})()'); await a.drag((v[0]-40, v[1]), (v[0]+60, v[1]+40)); assert await a.ev('ovCv.width===pdfCv.width&&imgCv.width===pdfCv.width') and len(await a.annots()) == 1
    await a.ev('undo()'); assert await a.ev('ovCv.width') == 1

async def test_sharpening_only_what_is_on_screen(a):
    await a.open('heavy.pdf'); await a.ev("(()=>{ zoomTo(1.5*PT); pages[0].annots.push({type:'text',x:300,y:300,size:40,color:'#FF0000',font:'sys',bold:false,text:'NOTE'},{type:'text',x:2000,y:1500,size:40,color:'#FF0000',font:'sys',bold:false,text:'FAR'}); redrawOverlay(); })()"); await a.wait(2500)
    b = await a.ev('sharpBox'); assert b and (b[2]-b[0])*(b[3]-b[1]) < 4.5e6, b
    await a.ev('(()=>{viewerEl.scrollTop=1e6; viewerEl.scrollLeft=1e6;})()'); await a.wait(500); c = await a.ev('sharpBox'); assert c[2] == await a.ev('ovCv.width') and c != b, (b, c)

async def test_same_stamp_is_stored_once(a):
    await a.open('long.pdf'); await a.ev('''(async()=>{ const f=new File([await (await fetch('fx/stamp_photo.jpg')).blob()],'s.jpg',{type:'image/jpeg'}); const id=await putStampImg(trimAlpha(liftInk(await fileCanvas(f,1400),.5).cv,4)); await saveCustomStamps([{th:'ตรา',img:id,c:'#B91C1C'}]);
      for(let i=0;i<30;i++){ await useStamp(customStamps()[0]); placeAt(pages[i],{x:200,y:300}); } })()''')
    assert await a.ev('imgStore.size') == 1; kb = await a.ev('buildPdf(pages.slice(0,30)).then(b=>b.length/1024)'); one = await a.ev('buildPdf(pages.slice(0,1)).then(b=>b.length/1024)'); assert kb < one*1.6, (one, kb)
    await a.open('A.pdf'); await a.fresh_tab(); await a.ev('closeTab(tabs[0])'); assert await a.ev('imgStore.size') == 0; return f'30 stamped pages: {kb:.0f} KB'

async def test_pictures_in_undo_are_kept(a):
    await a.open('A.pdf', 'B.pdf'); await a.ev("(async()=>{ await activateTab(tabs[0]); await placeImagesOnPage([new File([await (await fetch('fx/logo.png')).blob()],'l.png',{type:'image/png'})]); deleteSel(); await closeTab(tabs[1]); undo(); })()"); await a.wait(200)
    assert await a.annots() == ['img'] and await a.ev('imgStore.has(pages[0].annots[0].id)')

async def test_fast_page_flipping_settles(a):
    await a.open('set20.pdf'); await a.ev("(async()=>{ for(let i=0;i<20;i++){ goToPage(i); await new Promise(r=>setTimeout(r,i%3*25)); } })()"); await a.until('frontBusy===0&&!renderTask&&!pumping&&!thumbsBusy', 60000); assert await a.ev('current') == 19 and await a.ev('Math.abs(pdfCv.width-pxBox(dispSize(pages[19])).W)<=1')
