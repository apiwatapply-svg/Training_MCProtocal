# PLC MC Protocol Workshop Tool

เครื่องมือสำหรับ workshop การอ่าน/เขียนข้อมูล Mitsubishi PLC ผ่าน MC Protocol สำหรับงาน Maintenance

## Quick Start

```bash
pip install pymcprotocol pyinstaller
python plc_mc_protocol_workshop_tool.py
```

## Documents

- [Mitsubishi MC Protocol Training Guideline (PDF)](docs/Mitsubishi_MC_Protocol_Training_Guideline.pdf)
- [Mitsubishi MC Protocol Training Guideline (DOCX)](docs/Mitsubishi_MC_Protocol_Training_Guideline.docx)

## Main Features

- Connect Mitsubishi PLC ผ่าน MC Protocol 3E TCP
- เลือก Data Code ได้ทั้ง `Binary` และ `ASCII`
- เพิ่ม/แก้ไข/คัดลอก/ลบ device ที่ต้องการอ่านจากหน้าโปรแกรม
- อ่าน/เขียน `Bit`, `Word`, และ `Signed Word`
- Auto Read ตาม polling interval
- บันทึก log เป็นไฟล์ `.dat`
- Save/Load setting ผ่าน `workshop_tool_config.json`

## Default Workshop Devices

- `M100`, `M101`: bit test
- `D100`, `D101`, `D102`: word/signed word test
- `TN0`: timer current value
- `CN0`: counter current value
- `M200`, `M210`: alarm/status flag
- `D200`, `D201`, `D300`: production/cycle/error values

รายละเอียดการใช้งานโปรแกรมอยู่ที่ [README_plc_mc_protocol_workshop_tool.md](README_plc_mc_protocol_workshop_tool.md)
