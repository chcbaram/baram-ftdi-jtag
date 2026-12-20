"""EEPROM 이미지가 libftdi ftdi_eeprom 결과와 같은지 확인한다. 장치 없이 실행된다.

    python3 -m unittest discover -s software/tests
"""

import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import baram_eeprom as ee  # noqa: E402

# ftdi_eeprom --build-eeprom software/eeprom/ftdi_eeprom/baram-jtag.conf (libftdi 1.5) 결과
FTDI_EEPROM_REF = bytes.fromhex(
    "01080304106000078032080000009a0ca620c61e00000000660000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000c0342004100520041004d00200342004100520041004d002d0046005400440049002d004a005400410047001e0342004a003200360031003200320030003000390033003000340035000203000000000000000000000000000000000000000000000000bd42"
)


class ImageTest(unittest.TestCase):
    def test_matches_libftdi(self):
        img = ee.build_image(ee.EepromConfig(serial="BJ261220093045", hw_rev=None))
        self.assertEqual(img, FTDI_EEPROM_REF)

    def test_parse_roundtrip(self):
        info = ee.parse_image(ee.build_image(ee.EepromConfig(serial="BJ261220093045")))
        self.assertEqual(info["state"], "valid")
        self.assertTrue(info["is_baram"])
        self.assertEqual(info["serial"], "BJ261220093045")
        self.assertEqual(info["hw_rev"], "R1.0")
        self.assertEqual(info["channel_a"], {"type": "FIFO", "driver": "D2XX"})
        self.assertEqual(info["channel_b"], {"type": "UART", "driver": "VCP"})
        self.assertEqual(info["max_power_ma"], 100)

    def test_blank(self):
        self.assertEqual(ee.parse_image(b"\xff" * 256), {"state": "blank"})

    def test_serial_format(self):
        t = dt.datetime(2026, 12, 20, 9, 30, 45, tzinfo=dt.timezone.utc)
        self.assertEqual(ee.make_serial(t), "BJ261220093045")
        self.assertTrue(ee.is_baram_serial("BJ261220093045"))
        self.assertTrue(ee.is_baram_serial("BJ261220093045B"))
        self.assertFalse(ee.is_baram_serial("FT12345"))
        self.assertEqual(ee.serial_time("BJ261220093045"), "2026-12-20 09:30:45 UTC")

    def test_too_long_strings(self):
        with self.assertRaises(ee.BaramError):
            ee.build_image(ee.EepromConfig(serial="X" * 40, product="Y" * 40))


if __name__ == "__main__":
    unittest.main()
