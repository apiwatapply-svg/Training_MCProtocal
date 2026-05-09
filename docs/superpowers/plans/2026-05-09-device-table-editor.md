# Device Table Editor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let users add, edit, delete, and persist MC Protocol devices from the app UI without editing Python source or JSON by hand.

**Architecture:** Keep the current single-file Tkinter app structure, but add small helper functions for device validation and default row construction so the UI and tests share the same rules. Add a modal editor for device rows and wire it into the existing `self.devices` list, `refresh_device_table()`, and config save/load flow.

**Tech Stack:** Python 3, Tkinter/ttk, pymcprotocol, unittest.

---

## File Structure

- Modify: `plc_mc_protocol_workshop_tool.py`
  - Add `DATA_TYPES`, `normalize_device_row()`, `new_device_row()`, and validation helpers near the existing `parse_device()`.
  - Add `DeviceEditorDialog` before `WorkshopApp`.
  - Add Add/Edit/Delete/Duplicate buttons to the device action area.
  - Update config loading to normalize older or manually edited device rows.
- Create: `tests/test_device_model.py`
  - Unit tests for device address validation, data type validation, and config row normalization.
- Modify: `README_plc_mc_protocol_workshop_tool.md`
  - Document how to add devices from the UI and what each data type means.

---

### Task 1: Add Device Row Model Helpers

**Files:**
- Modify: `plc_mc_protocol_workshop_tool.py`
- Create: `tests/test_device_model.py`

- [ ] **Step 1: Create unit tests for device row validation**

Create `tests/test_device_model.py`:

```python
import unittest

from plc_mc_protocol_workshop_tool import (
    DATA_TYPES,
    new_device_row,
    normalize_device_row,
    parse_device,
)


class DeviceModelTests(unittest.TestCase):
    def test_parse_device_accepts_supported_format_and_uppercases(self):
        self.assertEqual(parse_device(" m300 "), "M300")
        self.assertEqual(parse_device("d500"), "D500")
        self.assertEqual(parse_device("tn10"), "TN10")

    def test_parse_device_rejects_missing_number(self):
        with self.assertRaises(ValueError):
            parse_device("M")

    def test_parse_device_rejects_missing_prefix(self):
        with self.assertRaises(ValueError):
            parse_device("100")

    def test_data_types_include_current_read_paths(self):
        self.assertEqual(DATA_TYPES, ("Bit", "Word", "Signed Word"))

    def test_new_device_row_has_safe_defaults(self):
        row = new_device_row()
        self.assertEqual(row["enabled"], True)
        self.assertEqual(row["group"], "Custom")
        self.assertEqual(row["tag"], "New Device")
        self.assertEqual(row["device"], "M0")
        self.assertEqual(row["data_type"], "Bit")
        self.assertEqual(row["test_value"], "READ")
        self.assertEqual(row["purpose"], "")

    def test_normalize_device_row_keeps_known_values(self):
        row = normalize_device_row({
            "enabled": False,
            "group": "Alarm",
            "tag": "Door Open",
            "device": "m120",
            "data_type": "Bit",
            "test_value": "1",
            "read_value": "0",
            "result": "PASS",
            "purpose": "Door alarm",
        })
        self.assertEqual(row["enabled"], False)
        self.assertEqual(row["device"], "M120")
        self.assertEqual(row["read_value"], "0")
        self.assertEqual(row["result"], "PASS")

    def test_normalize_device_row_rejects_unknown_data_type(self):
        with self.assertRaises(ValueError):
            normalize_device_row({
                "device": "D100",
                "data_type": "Float",
            })


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to confirm they fail**

Run:

```bash
python -m unittest tests.test_device_model -v
```

Expected: FAIL because `DATA_TYPES`, `new_device_row`, and `normalize_device_row` do not exist yet.

- [ ] **Step 3: Add helper implementation**

In `plc_mc_protocol_workshop_tool.py`, add below `CONFIG_FILE`:

```python
DATA_TYPES = ("Bit", "Word", "Signed Word")
```

Replace `parse_device()` with:

```python
def parse_device(device_text: str) -> str:
    """Validate simple MC device addresses such as M100, D200, T0, C0, TN10."""
    device_text = str(device_text).strip().upper().replace(" ", "")
    if not re.match(r"^[A-Z]+[0-9]+$", device_text):
        raise ValueError(f"Device Address ไม่ถูกต้อง: {device_text}")
    return device_text
```

Add below `parse_device()`:

```python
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
    normalized["test_value"] = str(normalized.get("test_value", "READ")).strip() or "READ"
    normalized["read_value"] = str(normalized.get("read_value", ""))
    normalized["result"] = str(normalized.get("result", ""))
    normalized["purpose"] = str(normalized.get("purpose", ""))
    return normalized
```

- [ ] **Step 4: Run tests to verify helper behavior**

Run:

```bash
python -m unittest tests.test_device_model -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add plc_mc_protocol_workshop_tool.py tests/test_device_model.py
git commit -m "Add device row validation helpers"
```

---

### Task 2: Normalize Defaults and Loaded Config

**Files:**
- Modify: `plc_mc_protocol_workshop_tool.py`
- Modify: `tests/test_device_model.py`

- [ ] **Step 1: Add tests for default device compatibility**

Append to `DeviceModelTests` in `tests/test_device_model.py`:

```python
    def test_all_default_devices_are_valid_rows(self):
        from plc_mc_protocol_workshop_tool import DEFAULT_DEVICES

        normalized = [normalize_device_row(row) for row in DEFAULT_DEVICES]
        self.assertEqual(len(normalized), len(DEFAULT_DEVICES))
        self.assertTrue(all(row["device"] for row in normalized))
```

- [ ] **Step 2: Run the test**

Run:

```bash
python -m unittest tests.test_device_model -v
```

Expected: PASS after Task 1.

- [ ] **Step 3: Normalize app startup devices**

In `WorkshopApp.__init__`, replace:

```python
self.devices = [dict(item) for item in DEFAULT_DEVICES]
```

with:

```python
self.devices = [normalize_device_row(item) for item in DEFAULT_DEVICES]
```

- [ ] **Step 4: Normalize config load rows**

In `load_config()`, replace:

```python
devices = data.get("devices")
if isinstance(devices, list) and devices:
    self.devices = devices
```

with:

```python
devices = data.get("devices")
if isinstance(devices, list) and devices:
    self.devices = [normalize_device_row(item) for item in devices]
```

- [ ] **Step 5: Run tests**

Run:

```bash
python -m unittest tests.test_device_model -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add plc_mc_protocol_workshop_tool.py tests/test_device_model.py
git commit -m "Normalize configured device rows"
```

---

### Task 3: Add Device Editor Dialog

**Files:**
- Modify: `plc_mc_protocol_workshop_tool.py`

- [ ] **Step 1: Add dialog class**

Add this class above `class WorkshopApp(Tk):`

```python
class DeviceEditorDialog:
    def __init__(self, parent, title: str, device_row: dict):
        self.parent = parent
        self.result = None
        self.window = ttk.Toplevel(parent) if hasattr(ttk, "Toplevel") else None
        if self.window is None:
            from tkinter import Toplevel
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

        ttk.Checkbutton(body, text="Use this device", variable=self.enabled_var).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self._add_entry(body, 1, "Group", self.group_var, 28)
        self._add_entry(body, 2, "Tag Name", self.tag_var, 28)
        self._add_entry(body, 3, "Device", self.device_var, 18)

        ttk.Label(body, text="Data Type").grid(row=4, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(body, textvariable=self.data_type_var, values=DATA_TYPES, width=16, state="readonly").grid(row=4, column=1, sticky="ew", pady=4)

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
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(parent, textvariable=variable, width=width).grid(row=row, column=1, sticky="ew", pady=4)

    def ok(self):
        try:
            self.result = normalize_device_row({
                "enabled": self.enabled_var.get(),
                "group": self.group_var.get(),
                "tag": self.tag_var.get(),
                "device": self.device_var.get(),
                "data_type": self.data_type_var.get(),
                "test_value": self.test_value_var.get(),
                "purpose": self.purpose_var.get(),
            })
        except Exception as e:
            messagebox.showerror(APP_TITLE, str(e), parent=self.window)
            return
        self.window.destroy()

    def cancel(self):
        self.result = None
        self.window.destroy()
```

- [ ] **Step 2: Fix Toplevel import if needed**

If the implementation uses `Toplevel` directly, update the tkinter import block:

```python
from tkinter import (
    Tk, Toplevel, StringVar, BooleanVar, IntVar, END, BOTH, LEFT, RIGHT, X, Y,
    filedialog, messagebox
)
```

Then simplify dialog window creation to:

```python
self.window = Toplevel(parent)
```

- [ ] **Step 3: Run syntax check**

Run:

```bash
python -m py_compile plc_mc_protocol_workshop_tool.py
```

Expected: command exits with code 0.

- [ ] **Step 4: Commit**

```bash
git add plc_mc_protocol_workshop_tool.py
git commit -m "Add device editor dialog"
```

---

### Task 4: Wire Add/Edit/Delete/Duplicate Buttons

**Files:**
- Modify: `plc_mc_protocol_workshop_tool.py`

- [ ] **Step 1: Add buttons to the action frame**

In `_build_action_frame()`, before `Write Selected`, add:

```python
ttk.Button(frame, text="Add Device", command=self.add_device).pack(side=LEFT, padx=3)
ttk.Button(frame, text="Edit Device", command=self.edit_device).pack(side=LEFT, padx=3)
ttk.Button(frame, text="Duplicate", command=self.duplicate_device).pack(side=LEFT, padx=3)
ttk.Button(frame, text="Delete", command=self.delete_device).pack(side=LEFT, padx=3)
```

- [ ] **Step 2: Add device table mutation methods**

Add below `toggle_enabled_selected()`:

```python
def add_device(self):
    dialog = DeviceEditorDialog(self, "Add Device", new_device_row())
    if dialog.result is None:
        return
    self.devices.append(dialog.result)
    self.refresh_device_table()
    self.log_message("DEVICE", f"Added {dialog.result['tag']} | {dialog.result['device']}")


def edit_device(self):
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
    self.log_message("DEVICE", f"Edited {dialog.result['tag']} | {dialog.result['device']}")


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
    self.log_message("DEVICE", f"Duplicated {dialog.result['tag']} | {dialog.result['device']}")


def delete_device(self):
    indices = sorted(self.get_selected_indices(), reverse=True)
    if not indices:
        messagebox.showinfo(APP_TITLE, "กรุณาเลือก Device ที่ต้องการลบ")
        return
    if not messagebox.askyesno(APP_TITLE, f"ลบ Device จำนวน {len(indices)} แถว?"):
        return
    for idx in indices:
        removed = self.devices.pop(idx)
        self.log_message("DEVICE", f"Deleted {removed['tag']} | {removed['device']}")
    self.refresh_device_table()
```

- [ ] **Step 3: Make double-click edit instead of toggle, and add a checkbox-friendly toggle**

Keep double-click behavior if workshop users rely on it, or change it deliberately. Recommended minimal change:

```python
self.device_tree.bind("<Double-1>", self.edit_device)
```

Add a separate button near Add/Edit/Delete:

```python
ttk.Button(frame, text="Use On/Off", command=self.toggle_enabled_selected).pack(side=LEFT, padx=3)
```

- [ ] **Step 4: Run syntax check**

Run:

```bash
python -m py_compile plc_mc_protocol_workshop_tool.py
```

Expected: command exits with code 0.

- [ ] **Step 5: Commit**

```bash
git add plc_mc_protocol_workshop_tool.py
git commit -m "Add device table editing actions"
```

---

### Task 5: Manual UI Verification

**Files:**
- No source changes expected unless a bug is found.

- [ ] **Step 1: Launch the app**

Run:

```bash
python plc_mc_protocol_workshop_tool.py
```

Expected: main window opens.

- [ ] **Step 2: Verify Add Device**

Actions:
- Click `Add Device`.
- Enter `Group=Custom`, `Tag Name=Test M300`, `Device=M300`, `Data Type=Bit`, `Test Value=READ`.
- Click `OK`.

Expected:
- New row appears in the table.
- Device is enabled.
- `Read All` will include the row when connected.

- [ ] **Step 3: Verify Edit Device validation**

Actions:
- Select `Test M300`.
- Click `Edit Device`.
- Change `Device` to `BAD`.
- Click `OK`.

Expected:
- Error dialog says device address is invalid.
- Dialog remains open.

- [ ] **Step 4: Verify Delete**

Actions:
- Select `Test M300`.
- Click `Delete`.
- Confirm.

Expected:
- Row disappears from the table.

- [ ] **Step 5: Verify Save/Load**

Actions:
- Add `D500` with `Data Type=Word`.
- Click `Save Setting`.
- Close app.
- Reopen app.

Expected:
- `D500` row is restored from `workshop_tool_config.json`.

- [ ] **Step 6: Commit fixes if manual verification required changes**

```bash
git add plc_mc_protocol_workshop_tool.py
git commit -m "Fix device editor verification issues"
```

---

### Task 6: Update README

**Files:**
- Modify: `README_plc_mc_protocol_workshop_tool.md`

- [ ] **Step 1: Add usage section**

Add this section after the run instructions:

```markdown
## เพิ่ม Device ที่ต้องการอ่าน

ในหน้าโปรแกรมสามารถเพิ่มรายการอ่านค่าได้จากปุ่ม `Add Device`

- `Device`: ใส่ address เช่น `M300`, `D500`, `T0`, `C0`
- `Data Type = Bit`: ใช้กับ bit device เช่น `M`, `X`, `Y`
- `Data Type = Word`: ใช้กับ word/register เช่น `D`
- `Data Type = Signed Word`: ใช้กับ word 16-bit ที่ต้องการแสดงค่าติดลบ
- `Test Value = READ`: ใช้เมื่อต้องการอ่านอย่างเดียว ไม่เขียนค่าทดสอบ

หลังเพิ่มหรือแก้ไขรายการ ให้กด `Save Setting` เพื่อบันทึกไว้ใน `workshop_tool_config.json`
```

- [ ] **Step 2: Run tests**

Run:

```bash
python -m unittest tests.test_device_model -v
```

Expected: PASS.

- [ ] **Step 3: Commit**

```bash
git add README_plc_mc_protocol_workshop_tool.md
git commit -m "Document custom device editing"
```

---

## Final Verification

- [ ] Run:

```bash
python -m unittest tests.test_device_model -v
```

Expected: PASS.

- [ ] Run:

```bash
python -m py_compile plc_mc_protocol_workshop_tool.py
```

Expected: command exits with code 0.

- [ ] Run:

```bash
git status --short --branch
```

Expected: clean working tree after final commit.

---

## Self-Review

- Spec coverage: The plan covers adding, editing, deleting, duplicating, validating, saving, loading, and documenting custom MC Protocol devices.
- Placeholder scan: No placeholder implementation steps remain.
- Type consistency: Device rows consistently use `enabled`, `group`, `tag`, `device`, `data_type`, `test_value`, `read_value`, `result`, and `purpose`.
