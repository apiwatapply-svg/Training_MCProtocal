# PLC MC Protocol Workshop Tool

This tool is designed for a maintenance training workshop about reading and writing Mitsubishi PLC data through MC Protocol.

## Training Documents

- [Mitsubishi MC Protocol Training Guideline (PDF)](docs/Mitsubishi_MC_Protocol_Training_Guideline.pdf)
- [Mitsubishi MC Protocol Training Guideline (DOCX)](docs/Mitsubishi_MC_Protocol_Training_Guideline.docx)

## Installation

```bash
pip install pymcprotocol pyinstaller
```

## Run

```bash
python plc_mc_protocol_workshop_tool.py
```

## Add Devices To Read

Use the `Add Device` button in the application to add a custom PLC device.

- `Device`: enter an address such as `M300`, `D500`, `TN0`, or `CN0`.
- `Data Type = Bit`: use for bit devices such as `M`, `X`, or `Y`.
- `Data Type = Word`: use for word/register devices such as `D`, `TN`, or `CN`.
- `Data Type = Signed Word`: use for 16-bit word values that should be displayed as signed values.
- `Test Value = READ`: use this when the device should only be read and not written.
- `Bit` write values must be `0` or `1`.
- `Word` write values must be between `0` and `65535`.
- `Signed Word` write values must be between `-32768` and `32767`.

After adding or editing devices, click `Save Setting` to store the configuration in `workshop_tool_config.json`.

## Data Code

The application supports two MC Protocol data code modes:

- `Binary`: the default mode. It is compact and recommended for most workshop use.
- `ASCII`: use this when the PLC, Ethernet module, or gateway port is configured for ASCII MC Protocol.

The selected mode must match the PLC port setting. If it does not match, connection or device reads may fail.

## Build EXE

```bash
pyinstaller --onefile --windowed plc_mc_protocol_workshop_tool.py
```

The generated `.exe` file will be in the `dist` folder.

## Default Workshop Settings

- IP: `192.168.3.39`
- Port: `1388`
- Frame: `3E`
- Data Code: `Binary`
- Log Folder: `./PLC_Workshop_Log`
- Log File: `workshop_test_001.dat`

## Default Workshop Devices

- `M100 = 1`
- `M101 = 0`
- `D100 = 1234`
- `D101 = -100`
- `D102 = 4000`
- `TN0 = Read Timer Current Value`
- `CN0 = Read Counter Current Value`
- `M200 = 1`
- `M210 = 1`
- `D200 = 150`
- `D201 = 35`
- `D300 = 101`
