# PLC MC Protocol Workshop Tool

## เอกสารประกอบการอบรม

- [Mitsubishi MC Protocol Training Guideline (PDF)](docs/Mitsubishi_MC_Protocol_Training_Guideline.pdf)
- [Mitsubishi MC Protocol Training Guideline (DOCX)](docs/Mitsubishi_MC_Protocol_Training_Guideline.docx)

## วิธีติดตั้ง
```bash
pip install pymcprotocol pyinstaller
```

## วิธีรัน
```bash
python plc_mc_protocol_workshop_tool.py
```

## เพิ่ม Device ที่ต้องการอ่าน

ในหน้าโปรแกรมสามารถเพิ่มรายการอ่านค่าได้จากปุ่ม `Add Device`

- `Device`: ใส่ address เช่น `M300`, `D500`, `T0`, `C0`
- `Data Type = Bit`: ใช้กับ bit device เช่น `M`, `X`, `Y`
- `Data Type = Word`: ใช้กับ word/register เช่น `D`
- `Data Type = Signed Word`: ใช้กับ word 16-bit ที่ต้องการแสดงค่าติดลบ
- `Test Value = READ`: ใช้เมื่อต้องการอ่านอย่างเดียว ไม่เขียนค่าทดสอบ
- ค่าเขียน `Bit` ต้องเป็น `0` หรือ `1`
- ค่าเขียน `Word` ต้องอยู่ในช่วง `0` ถึง `65535`
- ค่าเขียน `Signed Word` ต้องอยู่ในช่วง `-32768` ถึง `32767`

หลังเพิ่มหรือแก้ไขรายการ ให้กด `Save Setting` เพื่อบันทึกไว้ใน `workshop_tool_config.json`

## Data Code

เลือกได้ 2 mode:

- `Binary`: ค่าเริ่มต้น เหมาะกับงานทั่วไปและส่งข้อมูลได้กระชับกว่า
- `ASCII`: ใช้เมื่อ PLC/Module/Gateway ตั้ง MC Protocol เป็น ASCII

ต้องเลือกให้ตรงกับ port setting ของ PLC ไม่เช่นนั้นอาจเชื่อมต่อหรืออ่านค่าไม่ได้

## วิธี Compile เป็น .exe
```bash
pyinstaller --onefile --windowed plc_mc_protocol_workshop_tool.py
```

ไฟล์ .exe จะอยู่ในโฟลเดอร์ `dist`

## ค่า Default สำหรับ Workshop
- IP: 192.168.3.39
- Port: 1388
- Frame: 3E
- Data Code: Binary
- Log Folder: ./PLC_Workshop_Log
- Log File: workshop_test_001.dat

## Device ที่ใช้ใน Workshop
- M100 = 1
- M101 = 0
- D100 = 1234
- D101 = -100
- D102 = 4000
- TN0 = Read Timer Current Value
- CN0 = Read Counter Current Value
- M200 = 1
- M210 = 1
- D200 = 150
- D201 = 35
- D300 = 101
