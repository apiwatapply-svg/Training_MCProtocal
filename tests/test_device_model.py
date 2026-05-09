import unittest

from plc_mc_protocol_workshop_tool import (
    DATA_TYPES,
    DEFAULT_DEVICES,
    new_device_row,
    normalize_device_row,
    parse_device,
    parse_write_value,
    to_commtype,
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

    def test_all_default_devices_are_valid_rows(self):
        normalized = [normalize_device_row(row) for row in DEFAULT_DEVICES]
        self.assertEqual(len(normalized), len(DEFAULT_DEVICES))
        self.assertTrue(all(row["device"] for row in normalized))

    def test_data_code_maps_to_pymcprotocol_commtype(self):
        self.assertEqual(to_commtype("Binary"), "binary")
        self.assertEqual(to_commtype("ASCII"), "ascii")
        self.assertEqual(to_commtype(" ascii "), "ascii")

    def test_data_code_rejects_unknown_value(self):
        with self.assertRaises(ValueError):
            to_commtype("UTF8")

    def test_timer_and_counter_defaults_use_current_value_word_devices(self):
        timer = next(row for row in DEFAULT_DEVICES if row["tag"] == "Timer Current")
        counter = next(row for row in DEFAULT_DEVICES if row["tag"] == "Counter Current")
        self.assertEqual(timer["device"], "TN0")
        self.assertEqual(timer["data_type"], "Word")
        self.assertEqual(counter["device"], "CN0")
        self.assertEqual(counter["data_type"], "Word")

    def test_parse_write_value_accepts_valid_ranges(self):
        self.assertEqual(parse_write_value("Bit", "0"), 0)
        self.assertEqual(parse_write_value("Bit", "1"), 1)
        self.assertEqual(parse_write_value("Word", "65535"), 65535)
        self.assertEqual(parse_write_value("Signed Word", "-32768"), -32768)
        self.assertEqual(parse_write_value("Signed Word", "32767"), 32767)

    def test_parse_write_value_rejects_out_of_range_values(self):
        invalid_cases = [
            ("Bit", "2"),
            ("Word", "-1"),
            ("Word", "65536"),
            ("Signed Word", "-32769"),
            ("Signed Word", "32768"),
        ]
        for data_type, value in invalid_cases:
            with self.subTest(data_type=data_type, value=value):
                with self.assertRaises(ValueError):
                    parse_write_value(data_type, value)


if __name__ == "__main__":
    unittest.main()
