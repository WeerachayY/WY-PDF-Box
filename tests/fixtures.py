"""PDFs and pictures made for the tests (nothing real in them)."""
import os, random
from PIL import Image, ImageDraw, ImageFilter
from reportlab.lib.pagesizes import A1, A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

def make(d):
    os.makedirs(d, exist_ok=True); f = lambda n, base=d: os.path.join(base, n)
    def pages(name, n, label, size=A4):
        c = canvas.Canvas(f(name), pagesize=size)
        for i in range(n):
            c.setFont('Helvetica-Bold', 60); c.drawString(60, size[1]-140, f'{label}{i+1}')
            c.setFont('Helvetica', 11)
            for k in range(30): c.drawString(60, size[1]-190-k*15, f'{label} page {i+1} line {k+1} lorem ipsum dolor sit amet')
            c.bookmarkPage(f'p{i}'); c.addOutlineEntry(f'{label} {i+1}', f'p{i}'); c.showPage()
        c.save()
    pages('A.pdf', 6, 'A'); pages('B.pdf', 6, 'B', (420, 300)); pages('long.pdf', 300, 'L')

    random.seed(1); W, H = landscape(A1)
    def linework(c, n):
        c.setLineWidth(.25)
        for _ in range(n):
            x, y = random.uniform(30, W-30), random.uniform(30, H-30); c.line(x, y, x+random.choice([0, 50]), y+random.choice([0, 40]))
    c = canvas.Canvas(f('heavy.pdf'), pagesize=(W, H)); linework(c, 60000); c.save()
    c = canvas.Canvas(f('set20.pdf'), pagesize=(W, H))
    for s in range(20): linework(c, 30000); c.setFont('Helvetica-Bold', 80); c.drawString(100, H-140, f'SHEET {s+1}'); c.showPage()
    c.save()

    for n in ('STSong-Light', 'HeiseiMin-W3'): pdfmetrics.registerFont(UnicodeCIDFont(n))
    c = canvas.Canvas(f('cjk.pdf'), pagesize=A4)
    c.setFont('STSong-Light', 40); c.drawString(60, 700, '锅炉系统图'); c.setFont('HeiseiMin-W3', 40); c.drawString(60, 600, '配管図'); c.save()

    c = canvas.Canvas(f('form.pdf'), pagesize=A4); c.drawString(60, 760, 'Form')
    c.acroForm.textfield(name='nm', x=60, y=700, width=300, height=24, value='hello world', fontSize=12)
    c.acroForm.checkbox(name='ok', x=60, y=650, size=18); c.save()

    lg = Image.new('RGB', (420, 300), 'white'); d = ImageDraw.Draw(lg)
    d.polygon([(110, 30), (310, 30), (310, 170), (210, 270), (110, 170)], fill=(25, 70, 160)); d.rectangle((120, 190, 300, 205), fill=(235, 120, 20)); lg.save(f('logo.png'))

    def paper(w, h, base):                      # greyish paper, uneven light, noise
        g = Image.linear_gradient('L').resize((w, h)).point(lambda v: base-10+v*20//255)
        n = Image.effect_noise((w, h), 8); m = Image.blend(g, n, .06).point(lambda v: min(255, v+int(base*.03)))
        return Image.merge('RGB', (m, m.point(lambda v: max(0, v-2)), m.point(lambda v: max(0, v-6))))
    im = paper(1200, 900, 225); d = ImageDraw.Draw(im); ink = (178, 30, 45)
    d.ellipse((300, 150, 900, 750), outline=ink, width=14); d.ellipse((334, 184, 866, 716), outline=ink, width=5); d.rectangle((430, 420, 770, 480), fill=ink)
    im.filter(ImageFilter.GaussianBlur(1.1)).save(f('stamp_photo.jpg'), quality=88)
    im = paper(900, 500, 208); d = ImageDraw.Draw(im)
    d.line([(150, 300), (260, 160), (330, 340), (430, 180), (520, 320), (700, 230)], fill=(30, 40, 120), width=9, joint='curve'); im.save(f('sig_photo.jpg'), quality=90)
