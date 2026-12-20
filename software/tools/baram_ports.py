"""BARAM-FTDI-JTAG 채널 B(UART) 시리얼 포트 찾기. macOS·Linux·Windows 공통 (pyserial).

OS마다 FT2232H 두 채널이 보이는 모습이 다르다.
- macOS(Apple 드라이버): /dev/cu.usbserial-<serial>0 / ...1  (FTDI VCP 드라이버면 ...A / ...B)
- Linux(ftdi_sio): location이 "1-2:1.0" / "1-2:1.1", by-id 이름에 if00 / if01
- Windows: EEPROM에서 채널 A를 D2XX로 두면 COM 포트는 채널 B 하나만 생긴다.
  FTDI 드라이버는 시리얼 끝에 A/B를 붙인다(BJ...B).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from baram_eeprom import PID, PRODUCT, VID, BaramError, is_baram_serial


@dataclass
class Port:
    device: str
    serial: Optional[str]      # 보드 시리얼 (A/B 접미사 제거)
    channel: Optional[str]     # "A", "B" 또는 None(판단 불가)
    is_baram: bool
    description: str
    board: str = ""            # 같은 보드의 두 채널을 묶는 키 (시리얼 또는 USB 위치)

    @property
    def role(self) -> Optional[str]:
        return {"A": "jtag", "B": "uart"}.get(self.channel or "")

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["role"] = self.role
        if self.role == "jtag":
            d["warning"] = "JTAG/SWD 전용 채널. OpenOCD가 사용하므로 시리얼 포트로 열지 말 것"
        return d


def _channel_of(p) -> Optional[str]:
    """pyserial ListPortInfo에서 FT2232H 채널을 추정한다."""
    loc = p.location or ""
    m = re.search(r":\d+\.(\d+)$", loc)          # Linux "1-2:1.1"
    if m:
        return "AB"[int(m.group(1))] if int(m.group(1)) < 2 else None
    sn = p.serial_number or ""
    if len(sn) >= 2 and sn[-1] in "AB" and is_baram_serial(sn):  # Windows FTDI 드라이버
        return sn[-1]
    dev = p.device or ""
    m = re.search(r"usbserial-.*?([01AB])$", dev)  # macOS
    if m:
        return {"0": "A", "1": "B"}.get(m.group(1), m.group(1))
    return None


def _base_serial(sn: Optional[str]) -> Optional[str]:
    if sn and len(sn) == 15 and sn[-1] in "AB" and is_baram_serial(sn[:-1]):
        return sn[:-1]
    return sn


def list_ports(only_baram: bool = False) -> list[Port]:
    try:
        from serial.tools import list_ports as lp
    except ImportError as exc:
        raise BaramError("pyserial이 없습니다", "pip install -r software/tools/requirements.txt") from exc

    out = []
    for p in lp.comports():
        if p.vid != VID or p.pid != PID:
            continue
        serial = _base_serial(p.serial_number)
        baram = (p.product == PRODUCT) or is_baram_serial(serial)
        if only_baram and not baram:
            continue
        out.append(Port(
            device=p.device,
            serial=serial,
            channel=_channel_of(p),
            is_baram=baram,
            description=p.description or "",
            board=serial or re.sub(r":\d+\.\d+$", "", p.location or "") or p.device[:-1],
        ))
    out.sort(key=lambda x: (x.serial or "", x.device))
    return out


def find_uart(serial: Optional[str] = None) -> Port:
    """채널 B 포트 하나를 고른다. 여러 보드가 있으면 serial로 지정해야 한다."""
    ports = list_ports()
    if serial:
        ports = [p for p in ports if p.serial == serial]
    # 같은 보드에서 채널 B를 우선, 채널을 모르면 보드당 포트가 하나일 때만 그것을 쓴다
    by_board: dict[str, list[Port]] = {}
    for p in ports:
        by_board.setdefault(p.board, []).append(p)

    candidates = []
    for plist in by_board.values():
        b = [p for p in plist if p.channel == "B"]
        if b:
            candidates.append(b[0])
        elif len(plist) == 1:
            candidates.append(plist[0])

    if not candidates:
        raise BaramError(
            "BARAM-FTDI-JTAG의 UART(채널 B) 포트를 찾지 못했습니다" + (f" (serial={serial})" if serial else ""),
            "보드 연결과 드라이버를 확인하고 `python3 software/tools/baram.py list`로 포트 목록을 보세요",
        )
    baram = [c for c in candidates if c.is_baram]
    if len(baram) == 1:
        return baram[0]
    if len(candidates) == 1:
        return candidates[0]
    lst = ", ".join(f"{c.device}({c.serial})" for c in candidates)
    raise BaramError(f"UART 후보가 여러 개입니다: {lst}", "--serial로 보드를 지정하세요")
