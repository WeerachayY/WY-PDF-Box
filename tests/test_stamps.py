"""Stamps, signatures and the cross-out dialog."""
import pypdf

async def test_custom_stamp_lines_and_logo(a):
    await a.open('A.pdf'); await a.pg.click('#btnStamp'); await a.menu('สร้างตราประทับเอง'); k = a.pg.keyboard
    for i, t in enumerate(['สำนักงาน', 'ตรวจสอบ', 'สาขา']):
        if i: await k.press('Enter')
        await k.type(t)
    await k.press('Enter'); assert (await a.pg.locator('.dlg [data-k=th]').input_value()).count('\n') == 2
    async with a.pg.expect_file_chooser() as fc: await a.pg.click('.dlg [data-act=logo]')
    await (await fc.value).set_files('build/fx/logo.png'); await a.until('!document.querySelector(".dlg [data-k=logoOpts]").hidden'); await a.pg.click('.dlg [data-k=th]'); await k.press('Control+Enter'); await a.until('!!placing')
    await a.click(300, 300); await a.wait(200); assert await a.annots() == ['img'] and await a.ev('!!customStamps()[0].logo')
    x = pypdf.PdfReader(await a.save('stamp.pdf')).pages[0]['/Annots'][0].get_object(); assert x['/Subtype'] == '/Stamp' and x['/Contents'] == 'สำนักงาน ตรวจสอบ สาขา'

async def test_real_stamp_from_photo_with_date(a):
    await a.open('A.pdf'); await a.pg.click('#btnStamp'); await a.menu('นำเข้าตรายางจริง')
    async with a.pg.expect_file_chooser() as fc: await a.pg.click('.dlg [data-act=pick]')
    await (await fc.value).set_files('build/fx/stamp_photo.jpg'); await a.until('!document.querySelector(".dlg [data-act=ok]").disabled'); await a.pg.locator('.dlg .box').screenshot(path='out/real_stamp.png')
    await a.pg.check('.dlg [data-k=dateBelow]'); await a.pg.fill('.dlg [data-k=name]', 'ตราบริษัท'); await a.pg.click('.dlg [data-act=ok]'); await a.until('!!placing'); await a.click(300, 300); await a.wait(200)
    assert await a.annots() == ['img', 'text'] and await a.ev('isGrouped(liveMulti())') and await a.ev('pages[0].annots[1].text===thaiDate()')
    clear = await a.ev('''(()=>{const s=imgStore.get(pages[0].annots[0].id), c=document.createElement('canvas'); c.width=s.w; c.height=s.h; const x=c.getContext('2d'); x.drawImage(s.bm,0,0); const d=x.getImageData(0,0,s.w,s.h).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]<10) n++; return n/(s.w*s.h)})()'''); assert clear > .6, clear
    await a.ev("saveCustomStamps([])"); assert await a.ev('idb.get("stampImgs").then(o=>Object.keys(o).length)') == 0

async def test_stamp_menu_date_row(a):
    await a.open('A.pdf'); await a.pg.click('#btnStamp'); await a.pg.click('.menu .dateCtl [data-d="-1"]'); assert await a.pg.locator('.menu .dcWarn').is_visible(); d = await a.ev('[thaiDate(), thaiDateLong(), thFmt(new Date(),"long")]'); assert d[1] == d[2] and d[0] != d[1]
    await a.pg.click('.menu .dcWarn button'); assert await a.ev('workDate.stamp') is None

async def test_cross_out_dialog(a):
    await a.open('A.pdf'); await a.pg.click('#btnStamp'); await a.menu('ขีดคร่อมสำเนา'); await a.pg.fill('.dlg [data-k=purpose]', 'สมัครงาน\nบริษัท เอบีซี'); await a.pg.fill('.dlg [data-k=name]', 'ทดสอบ')
    await a.pg.locator('.dlg .box').screenshot(path='out/cross.png'); await a.pg.click('.dlg [data-act=ok]'); await a.drag((115, 80), (480, 300)); t = await a.ev("pages[0].annots.filter(a=>a.type==='text').map(a=>a.text)")
    assert t[:2] == ['ใช้สำหรับ สมัครงาน', 'บริษัท เอบีซี เท่านั้น'] and t[3:] == ['สำเนาถูกต้อง', '(ทดสอบ)'], t; y = await a.ev("pages[0].annots.filter(a=>a.type==='text').slice(-2).map(a=>a.y)"); assert y[1]-y[0] > 50, 'room to sign'
    assert await a.ev('liveMulti().length===pages[0].annots.length')

async def test_signature_draw_and_use(a):
    await a.open('A.pdf'); await a.ev('sigDialog()'); b = await a.pg.locator('.sigPad').bounding_box(); m = a.pg.mouse; await m.move(b['x']+60, b['y']+90); await m.down()
    for i in range(12): await m.move(b['x']+60+i*22, b['y']+90+(30 if i % 2 else -30), steps=3)
    await m.up(); await a.pg.click('.dlg [data-act=ok]'); await a.until('!!placing'); await a.click(300, 300); await a.wait(150); assert await a.annots() == ['img'] and await a.ev('getSigs().then(l=>l.length)') == 1
