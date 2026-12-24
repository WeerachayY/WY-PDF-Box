# ชุดทดสอบ WY Pdf Box

เปิดแอปจริงใน Chromium (ผ่าน Playwright) แล้วใช้งานเหมือนคน: เปิดไฟล์ วาด ปั๊มตรา บันทึก เปิดใหม่ ฯลฯ
ไฟล์ PDF ที่ใช้ทดสอบสร้างขึ้นใหม่ทุกครั้ง ไม่มีเอกสารจริงอยู่ในนี้ — โฟลเดอร์นี้ไม่ถูกใช้โดยตัวแอป

```bash
cd tests
pip install playwright pypdf reportlab pillow && python -m playwright install chromium
npm install
python run.py              # ทั้งหมด
python run.py stamps       # เฉพาะไฟล์ test_stamps.py
python run.py -k tab       # เฉพาะข้อที่ชื่อมีคำว่า tab
```

- `run.py` สร้างแอปสำเนาใน `build/` (ใช้ไลบรารีจาก node_modules แทน CDN) แล้วรันทุกฟังก์ชัน `test_*`
- `test_defects.py` = บั๊กที่เคยเจอ ทีละข้อ กันไม่ให้กลับมาอีก
- ภาพหน้าจอที่เก็บระหว่างทดสอบอยู่ใน `out/`
