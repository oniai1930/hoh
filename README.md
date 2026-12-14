# HOH – ระบบเช็กชื่อเข้าสีชมพู

เว็บแอป Flask + SQLite สำหรับจัดการรายชื่อนักเรียนและเช็กชื่อกิจกรรม

## โครงสร้างโปรเจกต์
- `app.py` – Flask application
- `templates/` – หน้าเว็บ HTML
- `static/style.css` – ธีมสีชมพู
- `requirements.txt` – Python dependencies
- `render.yaml` – Render Blueprint

## Deploy บน Render
1. อัปโหลดไฟล์และโฟลเดอร์ทั้งหมดใน ZIP นี้ไปยัง root ของ GitHub repository `oniai1930/hoh` โดยคงโครงสร้างโฟลเดอร์ไว้
2. ตรวจสอบว่า `render.yaml` อยู่ระดับเดียวกับ `app.py` และ `requirements.txt`
3. ใน Render เลือก New → Blueprint แล้วเลือก repository และ branch `main`
4. กำหนดค่า `STAFF_PIN` เมื่อ Render ขอค่า ห้ามใช้รหัสเริ่มต้นในการใช้งานจริง
5. Blueprint สร้าง Persistent Disk ที่ `/var/data` เพื่อเก็บ SQLite database

หมายเหตุ: Persistent Disk ต้องใช้ Web Service plan ที่รองรับ disk และมีค่าใช้จ่ายตามแพ็กเกจ Render หากใช้แพ็กเกจที่ไม่มี disk ข้อมูล SQLite อาจไม่คงอยู่หลัง deploy/restart

## รันในเครื่อง
```bash
pip install -r requirements.txt
python app.py
```
เปิด `http://127.0.0.1:5000`

รหัสสตาฟเริ่มต้นในโค้ดคือ `1234` ควรตั้งค่า environment variable `STAFF_PIN` เป็นรหัสใหม่ก่อนใช้งานจริง
