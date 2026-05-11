"""
PLC MC Protocol Workshop Tool
สำหรับคอร์ส: การดึงข้อมูล Mitsubishi PLC ผ่าน MC Protocol สำหรับงาน Maintenance

ฟังก์ชันหลัก:
- ตั้งค่า PLC IP / Port / Timeout / Polling
- Connect / Disconnect / Ping
- Read / Write Device ที่ใช้ใน Workshop
- Auto Read
- Log ผลเป็นไฟล์ .dat โดยเลือก Folder และตั้งชื่อไฟล์ได้

Dependency:
    pip install pymcprotocol

Compile เป็น .exe:
    pyinstaller --onefile --windowed plc_mc_protocol_workshop_tool.py
"""

import csv
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from tkinter import (
    Tk,
    Toplevel,
    StringVar,
    BooleanVar,
    IntVar,
    END,
    BOTH,
    LEFT,
    RIGHT,
    X,
    Y,
    filedialog,
    messagebox,
)
from tkinter import ttk

try:
    import pymcprotocol
except ImportError:
    pymcprotocol = None


APP_TITLE = "PLC MC Protocol Workshop Tool"
CONFIG_FILE = "workshop_tool_config.json"
DATA_TYPES = ("Bit", "Word", "Signed Word")
DATA_CODE_OPTIONS = ("Binary", "ASCII")

DEFAULT_DEVICES = [
    {
        "enabled": True,
        "group": "Command",
        "tag": "Start Command",
        "device": "M100",
        "data_type": "Bit",
        "test_value": "1",
        "purpose": "สั่ง Set ค่าต่างๆ (M200, M210, D200, D201, D300)",
    },
    {
        "enabled": True,
        "group": "Command",
        "tag": "Reset Command",
        "device": "M101",
        "data_type": "Bit",
        "test_value": "1",
        "purpose": "สั่ง Reset เคลียร์ค่าต่างๆ กลับเป็น 0",
    },
    {
        "enabled": True,
        "group": "Status",
        "tag": "Alarm Flag",
        "device": "M200",
        "data_type": "Bit",
        "test_value": "-",
        "purpose": "อ่านสถานะ Alarm",
    },
    {
        "enabled": True,
        "group": "Status",
        "tag": "Machine Running",
        "device": "M210",
        "data_type": "Bit",
        "test_value": "-",
        "purpose": "อ่านสถานะ Machine Running",
    },
    {
        "enabled": True,
        "group": "Data",
        "tag": "Production Count",
        "device": "D200",
        "data_type": "Word",
        "test_value": "-",
        "purpose": "อ่านยอดผลิต",
    },
    {
        "enabled": True,
        "group": "Data",
        "tag": "Cycle Time",
        "device": "D201",
        "data_type": "Word",
        "test_value": "-",
        "purpose": "อ่าน Cycle Time",
    },
    {
        "enabled": True,
        "group": "Data",
        "tag": "Error Code",
        "device": "D300",
        "data_type": "Word",
        "test_value": "-",
        "purpose": "อ่าน Error Code",
    },
]


def resource_path(relative_path: str) -> Path:
    """รองรับ path เมื่อ compile ด้วย PyInstaller"""
    try:
        base_path = Path(sys._MEIPASS)  # type: ignore[attr-defined]
    except Exception:
        base_path = Path.cwd()
    return base_path / relative_path


def app_data_path(filename: str) -> Path:
    """เก็บ config ไว้ข้างไฟล์ .exe หรือ .py"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / filename
    return Path(__file__).resolve().parent / filename


def now_utc_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def now_local_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def safe_filename(name: str) -> str:
    name = name.strip()
    name = re.sub(r'[\\/:*?"<>|]', "_", name)
    if not name:
        name = "workshop_log"
    if not name.lower().endswith(".dat"):
        name += ".dat"
    return name


def parse_device(device_text: str) -> str:
    """ตรวจรูปแบบ Device แบบง่าย เช่น M100, D200, T0, C0"""
    device_text = str(device_text).strip().upper().replace(" ", "")
    if not re.match(r"^[A-Z]+[0-9]+$", device_text):
        raise ValueError(f"Device Address ไม่ถูกต้อง: {device_text}")
    return device_text


def new_device_row() -> dict:
    return {
        "enabled": True,
        "group": "Custom",
        "tag": "New Device",
        "device": "M0",
        "data_type": "Bit",
        "test_value": "READ",
        "read_value": "",
        "result": "",
        "purpose": "",
    }


def normalize_device_row(row: dict) -> dict:
    normalized = new_device_row()
    normalized.update(row)
    normalized["enabled"] = bool(normalized.get("enabled", True))
    normalized["group"] = str(normalized.get("group", "")).strip() or "Custom"
    normalized["tag"] = str(normalized.get("tag", "")).strip() or "New Device"
    normalized["device"] = parse_device(normalized.get("device", "M0"))
    normalized["data_type"] = str(normalized.get("data_type", "Bit")).strip()
    if normalized["data_type"] not in DATA_TYPES:
        raise ValueError(f"Data Type ไม่ถูกต้อง: {normalized['data_type']}")
    normalized["test_value"] = (
        str(normalized.get("test_value", "READ")).strip() or "READ"
    )
    normalized["read_value"] = str(normalized.get("read_value", ""))
    normalized["result"] = str(normalized.get("result", ""))
    normalized["purpose"] = str(normalized.get("purpose", ""))
    return normalized


def to_commtype(data_code: str) -> str:
    value = str(data_code).strip().lower()
    if value == "binary":
        return "binary"
    if value == "ascii":
        return "ascii"
    raise ValueError(f"Data Code ไม่ถูกต้อง: {data_code}")


def parse_write_value(data_type: str, value_text: str) -> int:
    try:
        value = int(str(value_text).strip())
    except Exception as exc:
        raise ValueError(f"Test Value ต้องเป็นตัวเลข: {value_text}") from exc

    if data_type == "Bit":
        if value not in (0, 1):
            raise ValueError("Bit Test Value ต้องเป็น 0 หรือ 1")
        return value
    if data_type == "Signed Word":
        if not -32768 <= value <= 32767:
            raise ValueError("Signed Word Test Value ต้องอยู่ระหว่าง -32768 ถึง 32767")
        return value
    if data_type == "Word":
        if not 0 <= value <= 65535:
            raise ValueError("Word Test Value ต้องอยู่ระหว่าง 0 ถึง 65535")
        return value
    raise ValueError(f"Data Type ไม่ถูกต้อง: {data_type}")


def to_uint16(value: int) -> int:
    """แปลง signed integer เป็น 16-bit unsigned สำหรับเขียนลง Word"""
    return value & 0xFFFF


def from_int16(raw_value: int) -> int:
    """แปลง 16-bit unsigned เป็น signed integer"""
    if raw_value >= 0x8000:
        return raw_value - 0x10000
    return raw_value


class PLCClient:
    """Wrapper สำหรับ pymcprotocol Type3E"""

    def __init__(self):
        self._client = None
        self.connected = False

    def connect(
        self, ip: str, port: int, timeout_sec: float = 3.0, data_code: str = "Binary"
    ) -> None:
        if pymcprotocol is None:
            raise RuntimeError(
                "ยังไม่ได้ติดตั้ง pymcprotocol กรุณาสั่ง pip install pymcprotocol"
            )

        socket.setdefaulttimeout(timeout_sec)

        client = pymcprotocol.Type3E()
        client.setaccessopt(commtype=to_commtype(data_code))
        client.connect(ip, port)
        self._client = client
        self.connected = True

    def disconnect(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
        self._client = None
        self.connected = False

    def ensure_connected(self) -> None:
        if not self.connected or self._client is None:
            raise RuntimeError("PLC ยังไม่ได้เชื่อมต่อ")

    def read_bit(self, device: str) -> int:
        self.ensure_connected()
        result = self._client.batchread_bitunits(headdevice=device, readsize=1)
        return int(result[0])

    def write_bit(self, device: str, value: int) -> None:
        self.ensure_connected()
        bit_value = 1 if int(value) else 0
        self._client.batchwrite_bitunits(headdevice=device, values=[bit_value])

    def read_word(self, device: str) -> int:
        self.ensure_connected()
        result = self._client.batchread_wordunits(headdevice=device, readsize=1)
        return int(result[0])

    def write_word(self, device: str, value: int, signed: bool = False) -> None:
        self.ensure_connected()
        write_value = to_uint16(int(value)) if signed else int(value)
        self._client.batchwrite_wordunits(headdevice=device, values=[write_value])


class DeviceEditorDialog:
    def __init__(self, parent, title: str, device_row: dict):
        self.parent = parent
        self.result = None
        self.window = Toplevel(parent)
        self.window.title(title)
        self.window.transient(parent)
        self.window.grab_set()
        self.window.resizable(False, False)

        row = normalize_device_row(device_row)
        self.enabled_var = BooleanVar(value=row["enabled"])
        self.group_var = StringVar(value=row["group"])
        self.tag_var = StringVar(value=row["tag"])
        self.device_var = StringVar(value=row["device"])
        self.data_type_var = StringVar(value=row["data_type"])
        self.test_value_var = StringVar(value=row["test_value"])
        self.purpose_var = StringVar(value=row["purpose"])

        body = ttk.Frame(self.window, padding=12)
        body.pack(fill=BOTH, expand=True)

        ttk.Checkbutton(body, text="Use this device", variable=self.enabled_var).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )
        self._add_entry(body, 1, "Group", self.group_var, 28)
        self._add_entry(body, 2, "Tag Name", self.tag_var, 28)
        self._add_entry(body, 3, "Device", self.device_var, 18)

        ttk.Label(body, text="Data Type").grid(
            row=4, column=0, sticky="w", padx=(0, 8), pady=4
        )
        ttk.Combobox(
            body,
            textvariable=self.data_type_var,
            values=DATA_TYPES,
            width=16,
            state="readonly",
        ).grid(row=4, column=1, sticky="ew", pady=4)

        self._add_entry(body, 5, "Test Value", self.test_value_var, 18)
        self._add_entry(body, 6, "Purpose", self.purpose_var, 40)

        buttons = ttk.Frame(body)
        buttons.grid(row=7, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(buttons, text="Cancel", command=self.cancel).pack(side=LEFT, padx=4)
        ttk.Button(buttons, text="OK", command=self.ok).pack(side=LEFT, padx=4)

        body.columnconfigure(1, weight=1)
        self.window.bind("<Return>", lambda _event: self.ok())
        self.window.bind("<Escape>", lambda _event: self.cancel())
        self.window.wait_window()

    def _add_entry(self, parent, row: int, label: str, variable, width: int):
        ttk.Label(parent, text=label).grid(
            row=row, column=0, sticky="w", padx=(0, 8), pady=4
        )
        ttk.Entry(parent, textvariable=variable, width=width).grid(
            row=row, column=1, sticky="ew", pady=4
        )

    def ok(self):
        try:
            self.result = normalize_device_row(
                {
                    "enabled": self.enabled_var.get(),
                    "group": self.group_var.get(),
                    "tag": self.tag_var.get(),
                    "device": self.device_var.get(),
                    "data_type": self.data_type_var.get(),
                    "test_value": self.test_value_var.get(),
                    "purpose": self.purpose_var.get(),
                }
            )
        except Exception as e:
            messagebox.showerror(APP_TITLE, str(e), parent=self.window)
            return
        self.window.destroy()

    def cancel(self):
        self.result = None
        self.window.destroy()


class WorkshopToolApp(Tk):
    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("1280x860")
        self.minsize(1100, 780)

        self.plc = PLCClient()
        self.auto_read_running = False
        self.worker_lock = threading.Lock()

        # Connection variables
        self.ip_var = StringVar(value="192.168.3.39")
        self.port_var = StringVar(value="1388")
        self.protocol_var = StringVar(value="TCP")
        self.frame_var = StringVar(value="3E")
        self.data_code_var = StringVar(value="Binary")
        self.timeout_var = StringVar(value="3")
        self.polling_var = StringVar(value="500")
        self.status_var = StringVar(value="Disconnected")

        # Logging variables
        self.enable_logging_var = BooleanVar(value=True)
        self.log_folder_var = StringVar(value=str(Path.cwd() / "PLC_Workshop_Log"))
        self.log_filename_var = StringVar(value="workshop_test_001.dat")
        self.log_mode_var = StringVar(value="Auto Log when Read/Write")
        self.write_mode_var = StringVar(value="Append")
        self.include_header_var = BooleanVar(value=True)

        self.devices = [normalize_device_row(item) for item in DEFAULT_DEVICES]
        self.tree_item_map = {}

        self._build_ui()
        self.load_config(auto=True)
        self.refresh_device_table()

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # --------------------------
    # UI
    # --------------------------
    def _build_ui(self):
        self._configure_style()

        root = ttk.Frame(self, padding=10)
        root.pack(fill=BOTH, expand=True)

        title = ttk.Label(
            root,
            text="PLC MC Protocol Workshop Tool",
            style="Title.TLabel",
        )
        title.pack(anchor="w", pady=(0, 8))

        self._build_connection_frame(root)
        self._build_logging_frame(root)
        self._build_device_frame(root)
        self._build_action_frame(root)
        self._build_message_log(root)

    def _configure_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(
            "Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#003B7A"
        )
        style.configure("Header.TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure(
            "StatusConnected.TLabel",
            foreground="#008000",
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "StatusDisconnected.TLabel",
            foreground="#B00020",
            font=("Segoe UI", 10, "bold"),
        )
        style.configure("TButton", padding=5)

    def _build_connection_frame(self, parent):
        frame = ttk.LabelFrame(
            parent, text="1) Connection Setting", padding=8, style="Header.TLabelframe"
        )
        frame.pack(fill=X, pady=4)

        row = ttk.Frame(frame)
        row.pack(fill=X)

        ttk.Label(row, text="PLC IP").pack(side=LEFT, padx=(0, 4))
        ttk.Entry(row, textvariable=self.ip_var, width=16).pack(side=LEFT, padx=(0, 10))

        ttk.Label(row, text="Port").pack(side=LEFT, padx=(0, 4))
        ttk.Entry(row, textvariable=self.port_var, width=8).pack(
            side=LEFT, padx=(0, 10)
        )

        ttk.Label(row, text="Protocol").pack(side=LEFT, padx=(0, 4))
        ttk.Combobox(
            row,
            textvariable=self.protocol_var,
            values=["TCP"],
            width=8,
            state="readonly",
        ).pack(side=LEFT, padx=(0, 10))

        ttk.Label(row, text="Frame").pack(side=LEFT, padx=(0, 4))
        ttk.Combobox(
            row, textvariable=self.frame_var, values=["3E"], width=8, state="readonly"
        ).pack(side=LEFT, padx=(0, 10))

        ttk.Label(row, text="Data Code").pack(side=LEFT, padx=(0, 4))
        ttk.Combobox(
            row,
            textvariable=self.data_code_var,
            values=DATA_CODE_OPTIONS,
            width=10,
            state="readonly",
        ).pack(side=LEFT, padx=(0, 10))

        ttk.Label(row, text="Timeout(s)").pack(side=LEFT, padx=(0, 4))
        ttk.Entry(row, textvariable=self.timeout_var, width=6).pack(
            side=LEFT, padx=(0, 10)
        )

        ttk.Label(row, text="Polling(ms)").pack(side=LEFT, padx=(0, 4))
        ttk.Entry(row, textvariable=self.polling_var, width=8).pack(
            side=LEFT, padx=(0, 10)
        )

        ttk.Button(row, text="Ping", command=self.ping_plc).pack(side=LEFT, padx=3)
        ttk.Button(row, text="Connect", command=self.connect_plc).pack(
            side=LEFT, padx=3
        )
        ttk.Button(row, text="Disconnect", command=self.disconnect_plc).pack(
            side=LEFT, padx=3
        )

        status_frame = ttk.Frame(frame)
        status_frame.pack(fill=X, pady=(6, 0))
        ttk.Label(status_frame, text="Status:").pack(side=LEFT)
        self.status_label = ttk.Label(
            status_frame,
            textvariable=self.status_var,
            style="StatusDisconnected.TLabel",
        )
        self.status_label.pack(side=LEFT, padx=(6, 0))

    def _build_logging_frame(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="2) Data Logging Setting (.dat)",
            padding=8,
            style="Header.TLabelframe",
        )
        frame.pack(fill=X, pady=4)

        row1 = ttk.Frame(frame)
        row1.pack(fill=X)

        ttk.Checkbutton(
            row1, text="Enable Logging", variable=self.enable_logging_var
        ).pack(side=LEFT, padx=(0, 10))

        ttk.Label(row1, text="Log Folder").pack(side=LEFT, padx=(0, 4))
        ttk.Entry(row1, textvariable=self.log_folder_var, width=55).pack(
            side=LEFT, padx=(0, 4), fill=X, expand=True
        )
        ttk.Button(row1, text="Browse", command=self.browse_log_folder).pack(
            side=LEFT, padx=3
        )
        ttk.Button(row1, text="Open Folder", command=self.open_log_folder).pack(
            side=LEFT, padx=3
        )

        row2 = ttk.Frame(frame)
        row2.pack(fill=X, pady=(6, 0))

        ttk.Label(row2, text="File Name").pack(side=LEFT, padx=(0, 4))
        ttk.Entry(row2, textvariable=self.log_filename_var, width=28).pack(
            side=LEFT, padx=(0, 10)
        )

        ttk.Label(row2, text="Log Mode").pack(side=LEFT, padx=(0, 4))
        ttk.Combobox(
            row2,
            textvariable=self.log_mode_var,
            values=[
                "Manual Log Only",
                "Auto Log when Read",
                "Auto Log when Read/Write",
                "Auto Log when Value Changes",
            ],
            width=28,
            state="readonly",
        ).pack(side=LEFT, padx=(0, 10))

        ttk.Label(row2, text="Write Mode").pack(side=LEFT, padx=(0, 4))
        ttk.Combobox(
            row2,
            textvariable=self.write_mode_var,
            values=["Append", "Overwrite"],
            width=12,
            state="readonly",
        ).pack(side=LEFT, padx=(0, 10))

        ttk.Checkbutton(
            row2, text="Include Header", variable=self.include_header_var
        ).pack(side=LEFT, padx=(0, 10))
        ttk.Button(row2, text="Test Log Write", command=self.test_log_write).pack(
            side=LEFT, padx=3
        )

    def _build_device_frame(self, parent):
        frame = ttk.LabelFrame(
            parent,
            text="3) Device Workshop Table",
            padding=8,
            style="Header.TLabelframe",
        )
        frame.pack(fill=BOTH, expand=True, pady=4)

        columns = (
            "enabled",
            "group",
            "tag",
            "device",
            "data_type",
            "test_value",
            "read_value",
            "result",
            "purpose",
        )
        self.device_tree = ttk.Treeview(
            frame, columns=columns, show="headings", height=13
        )

        headers = {
            "enabled": "Use",
            "group": "Group",
            "tag": "Tag Name",
            "device": "Device",
            "data_type": "Data Type",
            "test_value": "Test Value",
            "read_value": "Read Value",
            "result": "Result",
            "purpose": "Purpose",
        }

        widths = {
            "enabled": 55,
            "group": 110,
            "tag": 170,
            "device": 90,
            "data_type": 110,
            "test_value": 100,
            "read_value": 110,
            "result": 90,
            "purpose": 260,
        }

        for col in columns:
            self.device_tree.heading(col, text=headers[col])
            self.device_tree.column(col, width=widths[col], anchor="center")

        self.device_tree.column("purpose", anchor="w")
        self.device_tree.column("tag", anchor="w")

        y_scroll = ttk.Scrollbar(
            frame, orient="vertical", command=self.device_tree.yview
        )
        self.device_tree.configure(yscrollcommand=y_scroll.set)

        self.device_tree.pack(side=LEFT, fill=BOTH, expand=True)
        y_scroll.pack(side=RIGHT, fill=Y)

        self.device_tree.bind("<Double-1>", self.edit_device)

    def _build_action_frame(self, parent):
        frame = ttk.Frame(parent, padding=(0, 6))
        frame.pack(fill=X)

        ttk.Button(frame, text="Add Device", command=self.add_device).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Edit Device", command=self.edit_device).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Duplicate", command=self.duplicate_device).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Delete", command=self.delete_device).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Use On/Off", command=self.toggle_enabled_selected).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Write Selected", command=self.write_selected).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Write All Test Values", command=self.write_all).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Read Selected", command=self.read_selected).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Read All", command=self.read_all).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Start Auto Read", command=self.start_auto_read).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Stop Auto Read", command=self.stop_auto_read).pack(
            side=LEFT, padx=3
        )
        ttk.Button(frame, text="Save Log Now", command=self.save_log_now).pack(
            side=LEFT, padx=3
        )

        ttk.Button(frame, text="Save Setting", command=self.save_config).pack(
            side=RIGHT, padx=3
        )
        ttk.Button(frame, text="Load Setting", command=self.load_config).pack(
            side=RIGHT, padx=3
        )

    def _build_message_log(self, parent):
        frame = ttk.LabelFrame(
            parent, text="4) Message Log", padding=8, style="Header.TLabelframe"
        )
        frame.pack(fill=BOTH, expand=True, pady=4)

        log_frame = ttk.Frame(frame)
        log_frame.pack(fill=BOTH, expand=True)

        self.message_tree = ttk.Treeview(
            log_frame, columns=("time", "action", "message"), show="headings", height=10
        )
        self.message_tree.heading("time", text="Time")
        self.message_tree.heading("action", text="Action")
        self.message_tree.heading("message", text="Message")
        self.message_tree.column("time", width=150, anchor="center")
        self.message_tree.column("action", width=100, anchor="center")
        self.message_tree.column("message", width=900, anchor="w")

        y_scroll = ttk.Scrollbar(
            log_frame, orient="vertical", command=self.message_tree.yview
        )
        self.message_tree.configure(yscrollcommand=y_scroll.set)

        self.message_tree.pack(side=LEFT, fill=BOTH, expand=True)
        y_scroll.pack(side=RIGHT, fill=Y)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=X, pady=(5, 0))
        ttk.Button(
            btn_frame, text="Clear Message Log", command=self.clear_message_log
        ).pack(side=RIGHT)

    # --------------------------
    # Device table
    # --------------------------
    def refresh_device_table(self):
        for item in self.device_tree.get_children():
            self.device_tree.delete(item)

        self.tree_item_map.clear()

        for index, dev in enumerate(self.devices):
            enabled_mark = "✓" if dev.get("enabled") else ""
            item_id = self.device_tree.insert(
                "",
                END,
                values=(
                    enabled_mark,
                    dev["group"],
                    dev["tag"],
                    dev["device"],
                    dev["data_type"],
                    dev["test_value"],
                    dev.get("read_value", ""),
                    dev.get("result", ""),
                    dev["purpose"],
                ),
            )
            self.tree_item_map[item_id] = index

    def get_selected_indices(self):
        selected = self.device_tree.selection()
        return [
            self.tree_item_map[item] for item in selected if item in self.tree_item_map
        ]

    def get_enabled_indices(self):
        return [i for i, dev in enumerate(self.devices) if dev.get("enabled")]

    def toggle_enabled_selected(self, event=None):
        indices = self.get_selected_indices()
        if not indices:
            return
        for idx in indices:
            self.devices[idx]["enabled"] = not self.devices[idx].get("enabled", True)
        self.refresh_device_table()
        self.save_config(silent=True)

    def add_device(self):
        dialog = DeviceEditorDialog(self, "Add Device", new_device_row())
        if dialog.result is None:
            return
        self.devices.append(dialog.result)
        self.refresh_device_table()
        self.log_message(
            "DEVICE", f"Added {dialog.result['tag']} | {dialog.result['device']}"
        )
        self.save_config(silent=True)

    def edit_device(self, event=None):
        indices = self.get_selected_indices()
        if len(indices) != 1:
            messagebox.showinfo(APP_TITLE, "กรุณาเลือก Device 1 แถวที่ต้องการแก้ไข")
            return
        idx = indices[0]
        dialog = DeviceEditorDialog(self, "Edit Device", self.devices[idx])
        if dialog.result is None:
            return
        self.devices[idx] = dialog.result
        self.refresh_device_table()
        self.log_message(
            "DEVICE", f"Edited {dialog.result['tag']} | {dialog.result['device']}"
        )
        self.save_config(silent=True)

    def duplicate_device(self):
        indices = self.get_selected_indices()
        if len(indices) != 1:
            messagebox.showinfo(APP_TITLE, "กรุณาเลือก Device 1 แถวที่ต้องการคัดลอก")
            return
        row = normalize_device_row(self.devices[indices[0]])
        row["tag"] = f"{row['tag']} Copy"
        row["read_value"] = ""
        row["result"] = ""
        dialog = DeviceEditorDialog(self, "Duplicate Device", row)
        if dialog.result is None:
            return
        self.devices.append(dialog.result)
        self.refresh_device_table()
        self.log_message(
            "DEVICE", f"Duplicated {dialog.result['tag']} | {dialog.result['device']}"
        )
        self.save_config(silent=True)

    def delete_device(self):
        indices = sorted(self.get_selected_indices(), reverse=True)
        if not indices:
            messagebox.showinfo(APP_TITLE, "กรุณาเลือก Device ที่ต้องการลบ")
            return
        if not messagebox.askyesno(APP_TITLE, f"ลบ Device จำนวน {len(indices)} แถว?"):
            return
        for idx in indices:
            removed = self.devices.pop(idx)
            self.log_message(
                "DEVICE", f"Deleted {removed['tag']} | {removed['device']}"
            )
        self.refresh_device_table()
        self.save_config(silent=True)

    # --------------------------
    # Connection
    # --------------------------
    def connect_plc(self):
        def job():
            try:
                ip = self.ip_var.get().strip()
                port = int(self.port_var.get().strip())
                timeout = float(self.timeout_var.get().strip())
                data_code = self.data_code_var.get()

                self.set_status("Connecting...", "disconnected")
                self.log_message("CONNECT", f"Connecting to PLC {ip}:{port}")

                self.plc.disconnect()
                self.plc.connect(ip, port, timeout, data_code)

                self.set_status(f"Connected to {ip}:{port} ({data_code})", "connected")
                self.log_message("CONNECT", "Connected successfully")
                self.write_dat(
                    "CONNECT", "PLC", f"{ip}:{port}", "-", "-", "-", "PASS", "Connected"
                )
            except Exception as e:
                self.set_status("Disconnected", "disconnected")
                self.log_message("ERROR", f"Connection failed: {e}")
                self.write_dat(
                    "CONNECT", "PLC", self.ip_var.get(), "-", "-", "-", "FAIL", str(e)
                )

        self.run_worker(job)

    def disconnect_plc(self):
        self.stop_auto_read()
        try:
            self.plc.disconnect()
            self.set_status("Disconnected", "disconnected")
            self.log_message("DISCONNECT", "Disconnected from PLC")
            self.write_dat(
                "DISCONNECT",
                "PLC",
                self.ip_var.get(),
                "-",
                "-",
                "-",
                "PASS",
                "Disconnected",
            )
        except Exception as e:
            self.log_message("ERROR", f"Disconnect error: {e}")

    def ping_plc(self):
        ip = self.ip_var.get().strip()

        def job():
            try:
                if sys.platform.startswith("win"):
                    cmd = ["ping", "-n", "1", "-w", "1000", ip]
                else:
                    cmd = ["ping", "-c", "1", "-W", "1", ip]

                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode == 0:
                    self.log_message("PING", f"Ping {ip} success")
                    self.write_dat(
                        "PING", "PLC", ip, "-", "-", "-", "PASS", "Ping success"
                    )
                else:
                    self.log_message("PING", f"Ping {ip} failed")
                    self.write_dat(
                        "PING", "PLC", ip, "-", "-", "-", "FAIL", "Ping failed"
                    )
            except Exception as e:
                self.log_message("ERROR", f"Ping error: {e}")

        self.run_worker(job)

    def set_status(self, text: str, mode: str):
        def update():
            self.status_var.set(text)
            style = (
                "StatusConnected.TLabel"
                if mode == "connected"
                else "StatusDisconnected.TLabel"
            )
            self.status_label.configure(style=style)

        self.after(0, update)

    # --------------------------
    # Read / Write
    # --------------------------
    def read_selected(self):
        indices = self.get_selected_indices()
        if not indices:
            messagebox.showinfo(APP_TITLE, "กรุณาเลือกแถวที่ต้องการอ่าน")
            return
        self.read_indices(indices)

    def read_all(self):
        self.read_indices(self.get_enabled_indices())

    def write_selected(self):
        indices = self.get_selected_indices()
        if not indices:
            messagebox.showinfo(APP_TITLE, "กรุณาเลือกแถวที่ต้องการเขียน")
            return
        self.write_indices(indices)

    def write_all(self):
        self.write_indices(self.get_enabled_indices())

    def read_indices(self, indices):
        def job():
            for idx in indices:
                self.read_one(idx)
            self.after(0, self.refresh_device_table)

        self.run_worker(job)

    def write_indices(self, indices):
        def job():
            for idx in indices:
                self.write_one(idx)
            self.after(0, self.refresh_device_table)

        self.run_worker(job)

    def read_one(self, idx: int):
        dev = self.devices[idx]
        device = parse_device(dev["device"])
        data_type = dev["data_type"]

        try:
            if data_type == "Bit":
                read_value = self.plc.read_bit(device)
            elif data_type == "Signed Word":
                raw = self.plc.read_word(device)
                read_value = from_int16(raw)
            else:
                read_value = self.plc.read_word(device)

            read_value_str = str(read_value)
            prev_value_str = dev.get("prev_value")

            dev["read_value"] = read_value_str
            dev["result"] = "PASS"
            self.log_message("READ", f"{dev['tag']} | {device} = {read_value_str}")

            mode = self.log_mode_var.get()
            if mode in ("Auto Log when Read", "Auto Log when Read/Write"):
                self.write_dat(
                    "READ",
                    dev["tag"],
                    device,
                    data_type,
                    "-",
                    read_value_str,
                    "PASS",
                    "Read success",
                )
            elif mode == "Auto Log when Value Changes":
                if (
                    prev_value_str is None
                    or prev_value_str != read_value_str
                    or dev.get("prev_result") == "FAIL"
                ):
                    self.write_dat(
                        "READ",
                        dev["tag"],
                        device,
                        data_type,
                        "-",
                        read_value_str,
                        "PASS",
                        "Value changed",
                    )

            dev["prev_value"] = read_value_str
            dev["prev_result"] = "PASS"

        except Exception as e:
            dev["result"] = "FAIL"
            error_str = str(e)
            self.log_message("ERROR", f"Read failed: {device} | {error_str}")

            mode = self.log_mode_var.get()
            if mode in ("Auto Log when Read", "Auto Log when Read/Write"):
                self.write_dat(
                    "READ",
                    dev["tag"],
                    device,
                    data_type,
                    "-",
                    "-",
                    "FAIL",
                    error_str,
                )
            elif mode == "Auto Log when Value Changes":
                if (
                    dev.get("prev_result") != "FAIL"
                    or dev.get("prev_error") != error_str
                ):
                    self.write_dat(
                        "READ",
                        dev["tag"],
                        device,
                        data_type,
                        "-",
                        "-",
                        "FAIL",
                        error_str,
                    )
            dev["prev_result"] = "FAIL"
            dev["prev_error"] = error_str

    def write_one(self, idx: int):
        dev = self.devices[idx]
        device = parse_device(dev["device"])
        data_type = dev["data_type"]
        test_value = str(dev["test_value"]).strip().upper()

        if test_value in ("READ", "-", ""):
            self.log_message(
                "SKIP", f"Skip write: {dev['tag']} | {device} is read-only in workshop"
            )
            return

        try:
            if data_type == "Bit":
                value = parse_write_value(data_type, test_value)
                self.plc.write_bit(device, value)
            elif data_type == "Signed Word":
                value = parse_write_value(data_type, test_value)
                self.plc.write_word(device, value, signed=True)
            else:
                value = parse_write_value(data_type, test_value)
                self.plc.write_word(device, value, signed=False)

            dev["result"] = "WRITE OK"
            self.log_message("WRITE", f"{dev['tag']} | {device} = {test_value}")

            if self.log_mode_var.get() == "Auto Log when Read/Write":
                self.write_dat(
                    "WRITE",
                    dev["tag"],
                    device,
                    data_type,
                    test_value,
                    "-",
                    "PASS",
                    "Write success",
                )
        except Exception as e:
            dev["result"] = "WRITE FAIL"
            self.log_message("ERROR", f"Write failed: {device} | {e}")

            if self.log_mode_var.get() == "Auto Log when Read/Write":
                self.write_dat(
                    "WRITE",
                    dev["tag"],
                    device,
                    data_type,
                    test_value,
                    "-",
                    "FAIL",
                    str(e),
                )

    # --------------------------
    # Auto read
    # --------------------------
    def start_auto_read(self):
        if self.auto_read_running:
            return
        self.auto_read_running = True
        self.log_message("AUTO", "Start Auto Read")
        self.schedule_auto_read()

    def stop_auto_read(self):
        if self.auto_read_running:
            self.auto_read_running = False
            self.log_message("AUTO", "Stop Auto Read")

    def schedule_auto_read(self):
        if not self.auto_read_running:
            return

        indices = self.get_enabled_indices()

        def job():
            for idx in indices:
                self.read_one(idx)
            self.after(0, self.refresh_device_table)

        self.run_worker(job, allow_skip=True)

        try:
            interval = max(200, int(self.polling_var.get()))
        except Exception:
            interval = 1000
        self.after(interval, self.schedule_auto_read)

    # --------------------------
    # Logging
    # --------------------------
    def browse_log_folder(self):
        folder = filedialog.askdirectory(
            initialdir=self.log_folder_var.get() or str(Path.cwd())
        )
        if folder:
            self.log_folder_var.set(folder)

    def open_log_folder(self):
        folder = Path(self.log_folder_var.get())
        folder.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(folder))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.run(["open", str(folder)])
            else:
                subprocess.run(["xdg-open", str(folder)])
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"เปิดโฟลเดอร์ไม่สำเร็จ: {e}")

    def log_file_path(self) -> Path:
        folder = Path(self.log_folder_var.get()).expanduser()
        filename = safe_filename(self.log_filename_var.get())
        return folder / filename

    def ensure_log_header(self, path: Path):
        if not self.include_header_var.get():
            return

        if self.write_mode_var.get() == "Overwrite":
            # header จะถูกเขียนตอนเปิด mode w อยู่แล้ว
            return

        if path.exists() and path.stat().st_size > 0:
            return

        header = [
            "UTC_TIME",
            "LOCAL_TIME",
            "ACTION",
            "TAG_NAME",
            "DEVICE",
            "DATA_TYPE",
            "WRITE_VALUE",
            "READ_VALUE",
            "RESULT",
            "MESSAGE",
        ]
        with path.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(header)

    def write_dat(
        self,
        action: str,
        tag_name: str,
        device: str,
        data_type: str,
        write_value,
        read_value,
        result: str,
        message: str,
    ):
        if not self.enable_logging_var.get():
            return

        try:
            path = self.log_file_path()
            path.parent.mkdir(parents=True, exist_ok=True)

            # Overwrite ใช้เฉพาะครั้งแรกที่กด Test/Save หรือกรณี user ต้องการล้างใหม่
            # หลังจากเขียนแล้วจะเปลี่ยนกลับเป็น Append อัตโนมัติ เพื่อกันล้างไฟล์ซ้ำทุก action
            mode = "w" if self.write_mode_var.get() == "Overwrite" else "a"

            with path.open(mode, newline="", encoding="utf-8") as f:
                writer = csv.writer(f, delimiter=";")
                if self.include_header_var.get() and (
                    mode == "w" or path.stat().st_size == 0
                ):
                    writer.writerow(
                        [
                            "UTC_TIME",
                            "LOCAL_TIME",
                            "ACTION",
                            "TAG_NAME",
                            "DEVICE",
                            "DATA_TYPE",
                            "WRITE_VALUE",
                            "READ_VALUE",
                            "RESULT",
                            "MESSAGE",
                        ]
                    )
                writer.writerow(
                    [
                        now_utc_str(),
                        now_local_str(),
                        action,
                        tag_name,
                        device,
                        data_type,
                        write_value,
                        read_value,
                        result,
                        message,
                    ]
                )

            if self.write_mode_var.get() == "Overwrite":
                self.write_mode_var.set("Append")
        except Exception as e:
            self.log_message("ERROR", f"Cannot write .dat log: {e}")

    def test_log_write(self):
        self.write_dat(
            "TEST_LOG",
            "Logger",
            str(self.log_file_path()),
            "-",
            "-",
            "-",
            "PASS",
            "Test log write success",
        )
        self.log_message("LOG", f"Test log saved: {self.log_file_path()}")

    def save_log_now(self):
        for dev in self.devices:
            self.write_dat(
                "SNAPSHOT",
                dev["tag"],
                dev["device"],
                dev["data_type"],
                dev["test_value"],
                dev.get("read_value", ""),
                dev.get("result", ""),
                dev["purpose"],
            )
        self.log_message("LOG", f"Snapshot saved: {self.log_file_path()}")

    # --------------------------
    # Config
    # --------------------------
    def save_config(self, silent: bool = False):
        devices_to_save = []
        for dev in self.devices:
            dev_copy = dev.copy()
            for key in [
                "read_value",
                "result",
                "prev_value",
                "prev_result",
                "prev_error",
            ]:
                dev_copy.pop(key, None)
            devices_to_save.append(dev_copy)

        data = {
            "connection": {
                "ip": self.ip_var.get(),
                "port": self.port_var.get(),
                "protocol": self.protocol_var.get(),
                "frame": self.frame_var.get(),
                "data_code": self.data_code_var.get(),
                "timeout": self.timeout_var.get(),
                "polling": self.polling_var.get(),
            },
            "logging": {
                "enable_logging": self.enable_logging_var.get(),
                "log_folder": self.log_folder_var.get(),
                "log_filename": self.log_filename_var.get(),
                "log_mode": self.log_mode_var.get(),
                "write_mode": self.write_mode_var.get(),
                "include_header": self.include_header_var.get(),
            },
            "devices": devices_to_save,
        }

        path = app_data_path(CONFIG_FILE)
        try:
            with path.open("w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            if not silent:
                self.log_message("CONFIG", f"Setting saved: {path}")
        except Exception as e:
            if not silent:
                messagebox.showerror(APP_TITLE, f"บันทึก Setting ไม่สำเร็จ: {e}")

    def load_config(self, auto: bool = False):
        path = app_data_path(CONFIG_FILE)
        if not path.exists():
            if not auto:
                messagebox.showinfo(APP_TITLE, "ยังไม่พบไฟล์ Setting เดิม")
            return

        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            conn = data.get("connection", {})
            self.ip_var.set(conn.get("ip", self.ip_var.get()))
            self.port_var.set(conn.get("port", self.port_var.get()))
            self.protocol_var.set(conn.get("protocol", self.protocol_var.get()))
            self.frame_var.set(conn.get("frame", self.frame_var.get()))
            self.data_code_var.set(conn.get("data_code", self.data_code_var.get()))
            self.timeout_var.set(conn.get("timeout", self.timeout_var.get()))
            self.polling_var.set(conn.get("polling", self.polling_var.get()))

            log = data.get("logging", {})
            self.enable_logging_var.set(
                log.get("enable_logging", self.enable_logging_var.get())
            )
            self.log_folder_var.set(log.get("log_folder", self.log_folder_var.get()))
            self.log_filename_var.set(
                log.get("log_filename", self.log_filename_var.get())
            )
            self.log_mode_var.set(log.get("log_mode", self.log_mode_var.get()))
            self.write_mode_var.set(log.get("write_mode", self.write_mode_var.get()))
            self.include_header_var.set(
                log.get("include_header", self.include_header_var.get())
            )

            devices = data.get("devices")
            if isinstance(devices, list) and devices:
                self.devices = [normalize_device_row(item) for item in devices]

            self.refresh_device_table()
            if not auto:
                self.log_message("CONFIG", f"Setting loaded: {path}")
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"โหลด Setting ไม่สำเร็จ: {e}")

    # --------------------------
    # Utilities
    # --------------------------
    def log_message(self, action: str, message: str):
        def update():
            self.message_tree.insert("", END, values=(now_local_str(), action, message))
            children = self.message_tree.get_children()
            if len(children) > 300:
                self.message_tree.delete(children[0])
            self.message_tree.yview_moveto(1.0)

        self.after(0, update)

    def clear_message_log(self):
        for item in self.message_tree.get_children():
            self.message_tree.delete(item)

    def run_worker(self, target, allow_skip: bool = False):
        if self.worker_lock.locked():
            if not allow_skip:
                self.log_message("BUSY", "Another operation is running")
            return

        def wrapper():
            with self.worker_lock:
                try:
                    target()
                except Exception as e:
                    self.log_message("ERROR", str(e))

        threading.Thread(target=wrapper, daemon=True).start()

    def on_close(self):
        self.stop_auto_read()
        try:
            self.save_config()
        except Exception:
            pass
        try:
            self.plc.disconnect()
        except Exception:
            pass
        self.destroy()


if __name__ == "__main__":
    app = WorkshopToolApp()
    try:
        app.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            app.save_config(silent=True)
        except Exception:
            pass
