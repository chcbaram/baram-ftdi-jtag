"""BARAM-FTDI-JTAG EEPROM 이미지 생성과 USB 읽기/쓰기.

FT2232H(93C66) EEPROM 이미지를 직접 만든다. 배치는 libftdi `ftdi_eeprom`과
바이트 단위로 같게 맞췄다(검증: software/tests/test_eeprom_image.py).

USB 접근은 pyusb 제어 전송만 쓴다(0x90 읽기, 0x91 쓰기, 0x92 지우기).
인터페이스를 claim하지 않으므로 OS 시리얼 드라이버가 붙어 있어도 대부분 동작한다.
"""

from __future__ import annotations

import datetime as _dt
import os
import struct
import sys
from dataclasses import dataclass, field
from typing import Optional

VID = 0x0403
PID = 0x6010
RELEASE = 0x0700  # FT2232H bcdDevice

MANUFACTURER = "BARAM"
PRODUCT = "BARAM-FTDI-JTAG"
SERIAL_PREFIX = "BJ"
HW_REV = "R1.0"

EEPROM_SIZE = 256          # FT2232H는 93C66이어도 앞 256바이트(128워드)만 사용
CHIP_93C66 = 0x66
STRING_AREA = 0x9A         # 문자열 시작 위치 (libftdi와 동일)
USER_AREA = 0x1A           # 칩이 쓰지 않는 영역, 하드웨어 리비전 태그를 넣는다
USER_AREA_END = STRING_AREA
HWTAG_MAGIC = b"BRJ"

# 채널 타입 (FT2232H 0x00/0x01 바이트 하위 3비트)
CH_UART = 0x00
CH_FIFO = 0x01
CH_VCP = 0x08              # 1 = VCP 드라이버, 0 = D2XX

# FTDI 벤더 요청
REQ_RESET = 0x00
REQ_POLL_MODEM = 0x05
REQ_SET_LATENCY = 0x09
REQ_READ_EE = 0x90
REQ_WRITE_EE = 0x91
REQ_ERASE_EE = 0x92
REQ_OUT = 0x40
REQ_IN = 0xC0


class BaramError(Exception):
    """사용자에게 보여 줄 오류. hint에는 다음에 할 일을 적는다."""

    def __init__(self, message: str, hint: str = ""):
        super().__init__(message)
        self.hint = hint


# ---------------------------------------------------------------------------
# 시리얼 번호
# ---------------------------------------------------------------------------

def make_serial(now: Optional[_dt.datetime] = None) -> str:
    """기록 시각(UTC)으로 시리얼을 만든다. 예: BJ261220093045."""
    now = now or _dt.datetime.now(_dt.timezone.utc)
    return SERIAL_PREFIX + now.strftime("%y%m%d%H%M%S")


def is_baram_serial(serial: Optional[str]) -> bool:
    if not serial:
        return False
    s = serial.rstrip("AB") if len(serial) == 15 else serial
    return s.startswith(SERIAL_PREFIX) and len(s) == 14 and s[2:].isdigit()


def serial_time(serial: str) -> Optional[str]:
    """시리얼에 담긴 기록 시각을 ISO 문자열(UTC)로 돌려준다."""
    if not is_baram_serial(serial):
        return None
    try:
        t = _dt.datetime.strptime(serial[2:16], "%y%m%d%H%M%S")
    except ValueError:
        return None
    return t.strftime("%Y-%m-%d %H:%M:%S UTC")


# ---------------------------------------------------------------------------
# 이미지 생성 / 해석
# ---------------------------------------------------------------------------

@dataclass
class EepromConfig:
    serial: str
    manufacturer: str = MANUFACTURER
    product: str = PRODUCT
    vid: int = VID
    pid: int = PID
    max_power_ma: int = 100
    self_powered: bool = False
    remote_wakeup: bool = False
    cha_type: int = CH_FIFO
    cha_vcp: bool = False
    chb_type: int = CH_UART
    chb_vcp: bool = True
    hw_rev: Optional[str] = HW_REV


def checksum(data: bytes) -> int:
    """FTDI EEPROM 체크섬 (마지막 워드 제외 영역)."""
    crc = 0xAAAA
    for i in range(0, len(data), 2):
        crc ^= data[i] | (data[i + 1] << 8)
        crc = ((crc << 1) | (crc >> 15)) & 0xFFFF
    return crc


def _string_desc(text: str) -> bytes:
    raw = text.encode("utf-16-le")
    return bytes([len(raw) + 2, 0x03]) + raw


def build_image(cfg: EepromConfig) -> bytes:
    for name in ("manufacturer", "product", "serial"):
        v = getattr(cfg, name)
        if not v or not all(0x20 <= ord(c) < 0x7F for c in v):
            raise BaramError(f"{name} 문자열이 비었거나 ASCII가 아닙니다: {v!r}")

    img = bytearray(EEPROM_SIZE)
    img[0x00] = (cfg.cha_type & 0x07) | (CH_VCP if cfg.cha_vcp else 0)
    img[0x01] = (cfg.chb_type & 0x07) | (CH_VCP if cfg.chb_vcp else 0)
    struct.pack_into("<HHH", img, 0x02, cfg.vid, cfg.pid, RELEASE)
    img[0x08] = 0x80 | (0x40 if cfg.self_powered else 0) | (0x20 if cfg.remote_wakeup else 0)
    img[0x09] = min(cfg.max_power_ma, 500) // 2
    img[0x0A] = 0x08                      # use_serial
    img[0x18] = CHIP_93C66

    if cfg.hw_rev:
        tag = cfg.hw_rev.encode("ascii")
        if len(tag) > 16:
            raise BaramError("hw_rev는 16자 이하여야 합니다")
        blob = HWTAG_MAGIC + bytes([len(tag)]) + tag
        img[USER_AREA:USER_AREA + len(blob)] = blob

    pos = STRING_AREA
    for ptr, text in ((0x0E, cfg.manufacturer), (0x10, cfg.product), (0x12, cfg.serial)):
        desc = _string_desc(text)
        img[ptr] = pos
        img[ptr + 1] = len(desc)
        img[pos:pos + len(desc)] = desc
        pos += len(desc)
    # libftdi는 문자열 뒤에 빈 문자열 디스크립터(02 03)를 하나 더 둔다
    img[pos:pos + 2] = b"\x02\x03"
    pos += 2
    if pos > EEPROM_SIZE - 2:
        raise BaramError(f"문자열이 EEPROM에 들어가지 않습니다 ({pos - (EEPROM_SIZE - 2)}바이트 초과)")

    struct.pack_into("<H", img, EEPROM_SIZE - 2, checksum(bytes(img[:EEPROM_SIZE - 2])))
    return bytes(img)


def _read_string(img: bytes, ptr: int) -> Optional[str]:
    off, ln = img[ptr], img[ptr + 1]
    off &= EEPROM_SIZE - 1
    if ln < 2 or off + ln > EEPROM_SIZE or img[off + 1] != 0x03:
        return None
    try:
        return img[off + 2:off + ln].decode("utf-16-le")
    except UnicodeDecodeError:
        return None


def parse_image(img: bytes) -> dict:
    """EEPROM 이미지를 사람이 읽을 수 있는 dict로 바꾼다."""
    img = bytes(img[:EEPROM_SIZE])
    if all(b == 0xFF for b in img):
        return {"state": "blank"}
    crc_ok = checksum(img[:-2]) == struct.unpack_from("<H", img, EEPROM_SIZE - 2)[0]
    vid, pid, rel = struct.unpack_from("<HHH", img, 0x02)

    def chan(b: int) -> dict:
        t = {0: "UART", 1: "FIFO", 2: "CPU", 4: "FT1284"}.get(b & 0x07, f"0x{b & 7:x}")
        return {"type": t, "driver": "VCP" if b & CH_VCP else "D2XX"}

    hw_rev = None
    ua = img[USER_AREA:USER_AREA_END]
    if ua.startswith(HWTAG_MAGIC):
        n = ua[3]
        if 0 < n <= 16:
            hw_rev = ua[4:4 + n].decode("ascii", "replace")

    serial = _read_string(img, 0x12)
    return {
        "state": "valid" if crc_ok else "bad-checksum",
        "vid": f"{vid:04x}",
        "pid": f"{pid:04x}",
        "release": f"{rel:04x}",
        "channel_a": chan(img[0x00]),
        "channel_b": chan(img[0x01]),
        "self_powered": bool(img[0x08] & 0x40),
        "remote_wakeup": bool(img[0x08] & 0x20),
        "max_power_ma": img[0x09] * 2,
        "use_serial": bool(img[0x0A] & 0x08),
        "chip": f"0x{img[0x18]:02x}",
        "manufacturer": _read_string(img, 0x0E),
        "product": _read_string(img, 0x10),
        "serial": serial,
        "serial_time": serial_time(serial) if serial else None,
        "hw_rev": hw_rev,
        "is_baram": _read_string(img, 0x10) == PRODUCT,
    }


# ---------------------------------------------------------------------------
# USB 접근 (pyusb)
# ---------------------------------------------------------------------------

def _usb():
    """pyusb와 libusb 백엔드를 준비한다. libusb-package가 있으면 그 DLL을 쓴다."""
    try:
        import usb.core  # noqa: F401
        import usb.util  # noqa: F401
    except ImportError as exc:
        raise BaramError("pyusb가 없습니다", "pip install -r software/tools/requirements.txt") from exc
    import usb.core
    import usb.backend.libusb1 as libusb1

    backend = None
    try:
        import libusb_package  # type: ignore
        backend = libusb1.get_backend(find_library=lambda _: libusb_package.get_library_path())
    except ImportError:
        pass
    if backend is None:
        backend = libusb1.get_backend()
    if backend is None:
        raise BaramError(
            "libusb를 찾지 못했습니다",
            "pip install libusb-package (또는 macOS: brew install libusb, Linux: apt install libusb-1.0-0)",
        )
    return usb.core, backend


def _get_string(dev, index: int) -> Optional[str]:
    if not index:
        return None
    import usb.util
    try:
        return usb.util.get_string(dev, index)
    except Exception:  # 권한 없음, 드라이버 문제 등
        return None


@dataclass
class Device:
    dev: object = field(repr=False)
    bus: int
    address: int
    port_path: str
    manufacturer: Optional[str]
    product: Optional[str]
    serial: Optional[str]

    @property
    def is_baram(self) -> bool:
        return self.product == PRODUCT

    def to_dict(self) -> dict:
        return {
            "bus": self.bus,
            "address": self.address,
            "usb_path": self.port_path,
            "manufacturer": self.manufacturer,
            "product": self.product,
            "serial": self.serial,
            "is_baram": self.is_baram,
            "serial_time": serial_time(self.serial) if self.serial else None,
        }


def find_devices() -> list[Device]:
    core, backend = _usb()
    out = []
    for dev in core.find(find_all=True, idVendor=VID, idProduct=PID, backend=backend) or []:
        ports = getattr(dev, "port_numbers", None) or ()
        out.append(Device(
            dev=dev,
            bus=dev.bus,
            address=dev.address,
            port_path=f"{dev.bus}-" + ".".join(str(p) for p in ports) if ports else f"{dev.bus}:{dev.address}",
            manufacturer=_get_string(dev, dev.iManufacturer),
            product=_get_string(dev, dev.iProduct),
            serial=_get_string(dev, dev.iSerialNumber),
        ))
    out.sort(key=lambda d: (d.bus, d.port_path))
    return out


def select_device(serial: Optional[str] = None, usb_path: Optional[str] = None) -> Device:
    devs = find_devices()
    if serial:
        devs = [d for d in devs if d.serial == serial]
    if usb_path:
        devs = [d for d in devs if d.port_path == usb_path]
    if not devs:
        raise BaramError(
            "FT2232H(0403:6010) 장치를 찾지 못했습니다" + (f" (serial={serial})" if serial else ""),
            "USB 케이블을 확인하고 `python3 software/tools/baram.py list`로 연결 상태를 보세요",
        )
    if len(devs) > 1:
        lst = ", ".join(f"{d.serial or '시리얼 없음'}@{d.port_path}" for d in devs)
        raise BaramError(
            f"장치가 {len(devs)}개 연결되어 있습니다: {lst}",
            "--serial 또는 --usb-path로 하나를 지정하세요",
        )
    return devs[0]


def _ctrl(dev, req_type, req, value, index, data_or_len, timeout=1000):
    try:
        return dev.ctrl_transfer(req_type, req, value, index, data_or_len, timeout)
    except Exception as exc:  # usb.core.USBError
        msg = str(exc)
        hint = ""
        low = msg.lower()
        if "access" in low or "permission" in low or "errno 13" in low:
            if sys.platform.startswith("linux"):
                hint = "udev 규칙을 설치하세요: sudo cp software/setup/udev/99-baram-jtag.rules /etc/udev/rules.d/ && sudo udevadm control --reload && 재연결"
            elif sys.platform == "darwin":
                hint = "다른 프로그램(OpenOCD, 시리얼 터미널)이 장치를 쓰고 있지 않은지 확인하고, 그래도 안 되면 sudo로 실행해 보세요"
            else:
                hint = "Zadig로 Interface 0 드라이버를 WinUSB로 바꾸세요 (README의 Windows 절)"
        elif sys.platform == "win32" and ("not supported" in low or "entity not found" in low):
            hint = "Zadig로 Interface 0 드라이버를 WinUSB로 바꾸세요 (README의 Windows 절)"
        raise BaramError(f"USB 제어 전송 실패: {msg}", hint) from exc


def read_eeprom(dev: Device) -> bytes:
    data = bytearray()
    for word in range(EEPROM_SIZE // 2):
        buf = _ctrl(dev.dev, REQ_IN, REQ_READ_EE, 0, word, 2)
        if len(buf) != 2:
            raise BaramError(f"EEPROM 읽기 실패 @ 워드 {word}")
        data += bytes(buf)
    return bytes(data)


def _prepare_write(dev: Device) -> None:
    # libftdi가 MProg 동작을 따라 하는 준비 순서 (채널 A 인덱스 1)
    _ctrl(dev.dev, REQ_OUT, REQ_RESET, 0, 1, b"")
    _ctrl(dev.dev, REQ_IN, REQ_POLL_MODEM, 0, 1, 2)
    _ctrl(dev.dev, REQ_OUT, REQ_SET_LATENCY, 0x77, 1, b"")


def write_eeprom(dev: Device, image: bytes) -> None:
    if len(image) != EEPROM_SIZE:
        raise BaramError("이미지 크기가 256바이트가 아닙니다")
    _prepare_write(dev)
    for word in range(EEPROM_SIZE // 2):
        value = image[2 * word] | (image[2 * word + 1] << 8)
        _ctrl(dev.dev, REQ_OUT, REQ_WRITE_EE, value, word, b"")


def erase_eeprom(dev: Device) -> None:
    _prepare_write(dev)
    _ctrl(dev.dev, REQ_OUT, REQ_ERASE_EE, 0, 0, b"")


def reset_device(dev: Device) -> bool:
    """USB 포트 리셋으로 새 설명자를 다시 읽게 한다. 실패해도 괜찮다(재연결 안내)."""
    try:
        dev.dev.reset()
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# 파일
# ---------------------------------------------------------------------------

def software_dir() -> str:
    """software/ 폴더 (tools/의 상위)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_dir() -> str:
    """백업과 제작 이력을 저장할 곳.

    BARAM_DATA_DIR 환경변수 > 저장소 작업 사본의 software/eeprom/ > ~/.baram-ftdi-jtag
    (플러그인 캐시 안에 쓰면 업데이트 때 지워지므로 저장소가 아니면 홈 폴더를 쓴다)
    """
    env = os.environ.get("BARAM_DATA_DIR")
    if env:
        path = env
    elif os.path.join(".claude", "plugins") not in software_dir():
        path = os.path.join(software_dir(), "eeprom")
    else:
        path = os.path.join(os.path.expanduser("~"), ".baram-ftdi-jtag")
    os.makedirs(path, exist_ok=True)
    return path
