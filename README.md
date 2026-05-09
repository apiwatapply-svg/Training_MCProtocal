# PLC MC Protocol Workshop Tool

A Windows workshop utility for reading and writing Mitsubishi PLC devices through MC Protocol for maintenance training.

## Quick Start

```bash
pip install pymcprotocol pyinstaller
python plc_mc_protocol_workshop_tool.py
```

## Documents

- [Mitsubishi MC Protocol Training Guideline (PDF)](docs/Mitsubishi_MC_Protocol_Training_Guideline.pdf)
- [Mitsubishi MC Protocol Training Guideline (DOCX)](docs/Mitsubishi_MC_Protocol_Training_Guideline.docx)

## Main Features

- Connect to a Mitsubishi PLC through MC Protocol 3E TCP.
- Select `Binary` or `ASCII` data code.
- Add, edit, duplicate, and delete devices from the application UI.
- Read and write `Bit`, `Word`, and `Signed Word` devices.
- Run automatic polling with a configurable interval.
- Save read/write activity to `.dat` log files.
- Save and load settings through `workshop_tool_config.json`.

## Default Workshop Devices

- `M100`, `M101`: bit test devices.
- `D100`, `D101`, `D102`: word and signed word test devices.
- `TN0`: timer current value.
- `CN0`: counter current value.
- `M200`, `M210`: alarm and machine status flags.
- `D200`, `D201`, `D300`: production count, cycle time, and error code values.

For detailed usage instructions, see [README_plc_mc_protocol_workshop_tool.md](README_plc_mc_protocol_workshop_tool.md).
