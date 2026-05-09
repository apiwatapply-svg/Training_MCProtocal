# PLC MC Protocol Workshop Tool

## วิธีติดตั้ง
```bash
pip install pymcprotocol pyinstaller
```

## วิธีรัน
```bash
python plc_mc_protocol_workshop_tool.py
```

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
- T0 = Read
- C0 = Read
- M200 = 1
- M210 = 1
- D200 = 150
- D201 = 35
- D300 = 101
