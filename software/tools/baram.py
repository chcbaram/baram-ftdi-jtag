#!/usr/bin/env python3
"""BARAM-FTDI-JTAG 도구 (macOS·Linux·Windows 공통)

  python3 software/tools/baram.py list                       연결된 보드와 UART 포트
  python3 software/tools/baram.py eeprom read|write|verify|erase|build
  python3 software/tools/baram.py hpm debug|flash|scan       HPM5361 (JTAG, hpm_sdk 필요)
  python3 software/tools/baram.py swd debug|flash|scan TARGET  ARM Cortex-M (SWD)
  python3 software/tools/baram.py esp32 port|flash ...       ESP32 다운로드 (채널 B UART)

모든 명령에 --json(기계가 읽는 출력)을 붙일 수 있다. 실패하면 종료 코드 1.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import baram_eeprom as ee  # noqa: E402
import baram_openocd as oc  # noqa: E402
from baram_eeprom import BaramError  # noqa: E402

HISTORY_FIELDS = ["serial", "written_utc", "hw_rev", "host_os", "note"]


# ---------------------------------------------------------------------------
# 출력 도우미
# ---------------------------------------------------------------------------

class Out:
    def __init__(self, as_json: bool):
        self.json = as_json

    def info(self, msg: str = "") -> None:
        if not self.json:
            print(msg)

    def result(self, data: dict) -> None:
        if self.json:
            print(json.dumps({"ok": True, **data}, ensure_ascii=False, indent=2))


def confirm(args, question: str) -> None:
    if args.yes:
        return
    if args.json or not sys.stdin.isatty():
        raise BaramError("확인이 필요한 작업입니다", "확인 후 --yes를 붙여 다시 실행하세요")
    ans = input(f"{question} [y/N] ").strip().lower()
    if ans not in ("y", "yes"):
        raise BaramError("사용자가 취소했습니다")


def hexdump(data: bytes) -> str:
    lines = []
    for i in range(0, len(data), 16):
        chunk = data[i:i + 16]
        hx = " ".join(f"{b:02x}" for b in chunk)
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"{i:04x}: {hx:<47}  {asc}")
    return "\n".join(lines)


def describe(info: dict) -> str:
    if info.get("state") == "blank":
        return "  (비어 있음: 기본값 0403:6010, 두 채널 모두 VCP로 동작)"
    a, b = info["channel_a"], info["channel_b"]
    return "\n".join([
        f"  상태       : {info['state']}",
        f"  VID:PID    : {info['vid']}:{info['pid']}",
        f"  제조사     : {info['manufacturer']}",
        f"  제품명     : {info['product']}",
        f"  시리얼     : {info['serial']}" + (f"  (기록 {info['serial_time']})" if info.get("serial_time") else ""),
        f"  HW 리비전  : {info['hw_rev'] or '-'}",
        f"  채널 A     : {a['type']} / {a['driver']}",
        f"  채널 B     : {b['type']} / {b['driver']}",
        f"  전원       : {'self' if info['self_powered'] else 'bus'} powered, {info['max_power_ma']} mA",
    ])


# ---------------------------------------------------------------------------
# list
# ---------------------------------------------------------------------------

def cmd_list(args, out: Out) -> int:
    import baram_ports as bp

    devices, usb_error = [], None
    try:
        devices = [d.to_dict() for d in ee.find_devices()]
    except BaramError as exc:
        usb_error = {"error": str(exc), "hint": exc.hint}
    ports = []
    try:
        ports = [p.to_dict() for p in bp.list_ports()]
    except BaramError as exc:
        usb_error = usb_error or {"error": str(exc), "hint": exc.hint}

    out.result({"devices": devices, "ports": ports, "usb_error": usb_error})
    if out.json:
        return 0
    if usb_error:
        out.info(f"USB 목록을 읽지 못했습니다: {usb_error['error']}\n  → {usb_error['hint']}")
    if not devices and not usb_error:
        out.info("연결된 FT2232H(0403:6010) 장치가 없습니다.")
    for d in devices:
        tag = "BARAM-FTDI-JTAG" if d["is_baram"] else (d["product"] or "EEPROM 미설정 또는 다른 FT2232H")
        out.info(f"- {tag}  serial={d['serial'] or '-'}  usb={d['usb_path']}")
        if d.get("serial_time"):
            out.info(f"    기록 시각 {d['serial_time']}")
    if ports:
        out.info("\n시리얼 포트:")
        for p in ports:
            ch = f"채널 {p['channel']}" if p["channel"] else "채널 ?"
            note = {"A": "  ⚠ JTAG/SWD 전용 (OpenOCD가 사용) · 시리얼 터미널로 열지 마세요",
                    "B": "  ← UART(타깃 콘솔·ESP32)"}.get(p["channel"], "")
            out.info(f"  {p['device']}  {ch}  serial={p['serial'] or '-'}{note}")
    return 0


# ---------------------------------------------------------------------------
# eeprom
# ---------------------------------------------------------------------------

def _history_path() -> str:
    return os.path.join(ee.data_dir(), "serials.csv")


def _history_serials() -> set[str]:
    path = _history_path()
    if not os.path.isfile(path):
        return set()
    with open(path, newline="", encoding="utf-8") as f:
        return {row["serial"] for row in csv.DictReader(f) if row.get("serial")}


def _append_history(serial: str, hw_rev: str | None, note: str) -> str:
    path = _history_path()
    new = not os.path.isfile(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HISTORY_FIELDS)
        if new:
            w.writeheader()
        w.writerow({
            "serial": serial,
            "written_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "hw_rev": hw_rev or "",
            "host_os": f"{platform.system()} {platform.release()}",
            "note": note or "",
        })
    return path


def _backup(image: bytes, serial: str | None) -> str:
    folder = os.path.join(ee.data_dir(), "backup")
    os.makedirs(folder, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
    name = f"{serial or 'blank'}-{stamp}.bin"
    path = os.path.join(folder, name)
    with open(path, "wb") as f:
        f.write(image)
    return path


def _new_unique_serial(taken: set[str]) -> str:
    """기록 시각 시리얼. 같은 초에 이미 쓰인 값이면 1초 기다린 뒤 다시 만든다."""
    for _ in range(10):
        s = ee.make_serial()
        if s not in taken:
            return s
        time.sleep(1.0)
    raise BaramError("겹치지 않는 시리얼을 만들지 못했습니다")


def _config(args, serial: str) -> ee.EepromConfig:
    return ee.EepromConfig(serial=serial, hw_rev=None if args.hw_rev == "" else args.hw_rev)


def cmd_eeprom_build(args, out: Out) -> int:
    serial = args.set_serial or ee.make_serial()
    img = ee.build_image(_config(args, serial))
    if args.out:
        with open(args.out, "wb") as f:
            f.write(img)
    info = ee.parse_image(img)
    out.result({"image": info, "file": args.out, "hex": img.hex()})
    out.info(describe(info))
    out.info("\n" + hexdump(img))
    if args.out:
        out.info(f"\n저장: {args.out}")
    return 0


def cmd_eeprom_read(args, out: Out) -> int:
    dev = ee.select_device(args.serial, args.usb_path)
    img = ee.read_eeprom(dev)
    info = ee.parse_image(img)
    path = args.out or _backup(img, info.get("serial") or dev.serial)
    if args.out:
        with open(args.out, "wb") as f:
            f.write(img)
    out.result({"device": dev.to_dict(), "image": info, "file": path})
    out.info(f"장치 {dev.serial or '-'} @ {dev.port_path}")
    out.info(describe(info))
    if args.hex:
        out.info("\n" + hexdump(img))
    out.info(f"\n저장: {path}")
    return 0


def cmd_eeprom_write(args, out: Out) -> int:
    dev = ee.select_device(args.serial, args.usb_path)
    current = ee.read_eeprom(dev)
    cur = ee.parse_image(current)

    connected = {d.serial for d in ee.find_devices() if d.serial and d.port_path != dev.port_path}
    taken = connected | _history_serials()
    if args.set_serial:
        serial, reason = args.set_serial, "직접 지정"
    elif cur.get("state") == "valid" and ee.is_baram_serial(cur.get("serial")) and not args.new_serial:
        serial, reason = cur["serial"], "기존 시리얼 유지"
    else:
        serial, reason = _new_unique_serial(taken), "기록 시각으로 새로 발급"
    if serial in connected:
        raise BaramError(f"시리얼 {serial}은 연결된 다른 보드가 이미 쓰고 있습니다", "--new-serial로 새 번호를 받으세요")

    img = ee.build_image(_config(args, serial))
    new = ee.parse_image(img)
    same = img == current

    out.info(f"장치 {dev.serial or '-'} @ {dev.port_path}")
    out.info("현재:")
    out.info(describe(cur))
    out.info(f"\n기록할 내용 (시리얼: {reason}):")
    out.info(describe(new))

    if args.dry_run:
        out.result({"dry_run": True, "device": dev.to_dict(), "current": cur, "new": new,
                    "serial_reason": reason, "unchanged": same, "hex": img.hex()})
        out.info("\n" + hexdump(img))
        out.info("\n--dry-run: 아무것도 쓰지 않았습니다.")
        return 0
    if same and not args.force:
        out.result({"written": False, "unchanged": True, "device": dev.to_dict(), "image": new})
        out.info("\n이미 같은 내용입니다. 쓰지 않았습니다 (--force로 다시 쓰기).")
        return 0

    confirm(args, f"\n{dev.serial or '이 장치'}의 EEPROM을 위 내용으로 덮어쓸까요?")
    backup = _backup(current, cur.get("serial") or dev.serial)
    out.info(f"백업: {backup}")
    ee.write_eeprom(dev, img)
    readback = ee.read_eeprom(dev)
    if readback != img:
        diff = next(i for i in range(len(img)) if img[i] != readback[i])
        raise BaramError(f"검증 실패: 0x{diff:02x}부터 다릅니다", f"백업 파일로 되돌릴 수 있습니다: {backup}")
    hist = _append_history(serial, new.get("hw_rev"), args.note)
    reset = ee.reset_device(dev)
    out.result({"written": True, "device": dev.to_dict(), "image": new, "backup": backup,
                "history": hist, "usb_reset": reset, "next": "USB를 뽑았다 다시 꽂으세요"})
    out.info(f"쓰기와 검증 완료. 이력: {hist}")
    out.info("USB를 뽑았다 다시 꽂으면 새 이름·시리얼로 잡힙니다. 그다음 `python3 software/tools/baram.py list`로 확인하세요.")
    return 0


def cmd_eeprom_verify(args, out: Out) -> int:
    dev = ee.select_device(args.serial, args.usb_path)
    img = ee.read_eeprom(dev)
    info = ee.parse_image(img)
    problems = []
    if info.get("state") != "valid":
        problems.append(f"EEPROM 상태: {info.get('state')}")
    else:
        expect = ee.parse_image(ee.build_image(_config(args, info["serial"] or "X")))
        for key in ("vid", "pid", "manufacturer", "product", "channel_a", "channel_b",
                    "self_powered", "max_power_ma", "use_serial", "chip"):
            if info[key] != expect[key]:
                problems.append(f"{key}: {info[key]} (기대값 {expect[key]})")
        if not ee.is_baram_serial(info["serial"]):
            problems.append(f"시리얼 형식이 BJYYMMDDHHMMSS가 아님: {info['serial']}")
    out.result({"device": dev.to_dict(), "image": info, "problems": problems, "valid": not problems})
    out.info(describe(info))
    if problems:
        out.info("\n문제:")
        for p in problems:
            out.info(f"  - {p}")
        out.info("  → `python3 software/tools/baram.py eeprom write`로 다시 쓰세요")
        return 1
    out.info("\nBARAM-FTDI-JTAG 설정이 맞습니다.")
    return 0


def cmd_eeprom_erase(args, out: Out) -> int:
    dev = ee.select_device(args.serial, args.usb_path)
    current = ee.read_eeprom(dev)
    confirm(args, f"{dev.serial or '이 장치'}의 EEPROM을 지울까요? (기본값 0403:6010, 두 채널 VCP로 돌아감)")
    backup = _backup(current, ee.parse_image(current).get("serial") or dev.serial)
    ee.erase_eeprom(dev)
    out.result({"erased": True, "backup": backup})
    out.info(f"지웠습니다. 백업: {backup}\nUSB를 다시 꽂으세요.")
    return 0


# ---------------------------------------------------------------------------
# OpenOCD (hpm / swd)
# ---------------------------------------------------------------------------

def run_openocd(args, out: Out, extra: list[str], commands: list[str]) -> int:
    exe = oc.find_openocd()
    cmd = [exe, *extra]
    for c in commands:
        cmd += ["-c", c]
    env = oc.env_for(args.serial, args.any)
    if args.print_cmd:
        out.result({"command": cmd, "env": {k: env[k] for k in ("BARAM_SERIAL", "BARAM_ANY") if k in env}})
        out.info(subprocess.list2cmdline(cmd) if os.name == "nt" else " ".join(_shq(c) for c in cmd))
        return 0
    out.info("$ " + " ".join(_shq(c) for c in cmd))
    if out.json:
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
        print(json.dumps({"ok": proc.returncode == 0, "command": cmd, "returncode": proc.returncode,
                          "output": (proc.stdout + proc.stderr)[-8000:]}, ensure_ascii=False, indent=2))
        return 0 if proc.returncode == 0 else 1
    try:
        return subprocess.call(cmd, env=env)
    except KeyboardInterrupt:
        return 0


def _shq(s: str) -> str:
    import shlex
    return shlex.quote(s)


def _gdb_cmds(args) -> list[str]:
    # OpenOCD 0.12.0은 gdb_port 형식만 안다 (최신판도 이 형식을 계속 받음)
    return [f"gdb_port {args.gdb_port}", f"telnet_port {args.telnet_port}", "tcl_port disabled"]


def cmd_hpm(args, out: Out) -> int:
    board = None if args.board in ("", "none") else args.board
    base = oc.hpm_args(args.hpm_sdk, args.soc, board)
    if args.action == "debug":
        out.info(f"GDB 서버: localhost:{args.gdb_port}  (Ctrl+C로 종료)")
        return run_openocd(args, out, base, _gdb_cmds(args))
    if args.action == "flash":
        if not board:
            raise BaramError("플래시에는 보드 설정(--board)이 필요합니다", "예: --board hpm5300evk.cfg")
        return run_openocd(args, out, base, [oc.program_cmd(args.image, args.address)])
    return run_openocd(args, out, base, ["init", "scan_chain", "targets", "shutdown"])


def cmd_swd(args, out: Out) -> int:
    base = oc.swd_args(args.target)
    if args.action == "debug":
        out.info(f"GDB 서버: localhost:{args.gdb_port}  (Ctrl+C로 종료)")
        return run_openocd(args, out, base, _gdb_cmds(args))
    if args.action == "flash":
        return run_openocd(args, out, base, [oc.program_cmd(args.image, args.address)])
    return run_openocd(args, out, base, ["init", "targets", "shutdown"])


# ---------------------------------------------------------------------------
# esp32
# ---------------------------------------------------------------------------

def cmd_esp32(args, out: Out) -> int:
    import baram_ports as bp

    port = bp.find_uart(args.serial)
    if args.action == "port":
        out.result({"port": port.to_dict()})
        out.info(port.device)
        return 0
    rest = [a for a in args.esptool_args if a != "--"]
    if not rest:
        raise BaramError("esptool 인자가 없습니다",
                         "예: python3 software/tools/baram.py esp32 flash -- --chip esp32 write_flash 0x0 firmware.bin")
    cmd = [sys.executable, "-m", "esptool", "--port", port.device, "--baud", str(args.baud), *rest]
    out.info(f"포트 {port.device} (serial={port.serial})")
    out.info("$ " + " ".join(_shq(c) for c in cmd))
    if out.json:
        proc = subprocess.run(cmd, capture_output=True, text=True)
        print(json.dumps({"ok": proc.returncode == 0, "port": port.device, "returncode": proc.returncode,
                          "output": (proc.stdout + proc.stderr)[-8000:],
                          "hint": "" if proc.returncode == 0 else
                          "자동 진입이 안 되면 BOOT를 누른 채 EN을 눌렀다 떼고 다시 실행"},
                         ensure_ascii=False, indent=2))
        return 0 if proc.returncode == 0 else 1
    rc = subprocess.call(cmd)
    if rc != 0:
        print("\n자동 다운로드 진입이 안 되면 보드의 BOOT를 누른 채 EN을 눌렀다 떼고 다시 실행하세요.")
    return rc


# ---------------------------------------------------------------------------
# argparse
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="JSON으로 출력")
    common.add_argument("-s", "--serial", help="보드 선택: 시리얼 번호 (예: BJ261220093045)")

    dev = argparse.ArgumentParser(add_help=False)
    dev.add_argument("--usb-path", help="보드 선택: list에 나오는 usb 경로")
    dev.add_argument("-y", "--yes", action="store_true", help="확인 질문 없이 진행")

    eeimg = argparse.ArgumentParser(add_help=False)
    eeimg.add_argument("--set-serial", help="시리얼 직접 지정 (기본: 기록 시각 BJYYMMDDHHMMSS)")
    eeimg.add_argument("--hw-rev", default=ee.HW_REV, help=f"하드웨어 리비전 태그 (기본 {ee.HW_REV}, 빈 문자열이면 생략)")

    ocd = argparse.ArgumentParser(add_help=False)
    ocd.add_argument("--any", action="store_true", help="EEPROM 미설정 보드도 허용 (제품명 검사 생략)")
    ocd.add_argument("--print-cmd", action="store_true", help="실행하지 않고 openocd 명령만 출력")
    ocd.add_argument("--gdb-port", type=int, default=3333)
    ocd.add_argument("--telnet-port", type=int, default=4444)
    ocd.add_argument("--address", help="bin 파일을 쓸 주소 (ELF/HEX면 생략)")

    p = argparse.ArgumentParser(prog="baram.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("list", parents=[common], help="연결된 보드와 시리얼 포트")
    sp.set_defaults(func=cmd_list)

    e = sub.add_parser("eeprom", help="EEPROM 설정").add_subparsers(dest="action", required=True)
    sp = e.add_parser("read", parents=[common, dev], help="읽어서 백업")
    sp.add_argument("--out", help="저장할 파일 (기본: 백업 폴더)")
    sp.add_argument("--hex", action="store_true", help="헥사 덤프 출력")
    sp.set_defaults(func=cmd_eeprom_read)
    sp = e.add_parser("write", parents=[common, dev, eeimg], help="BARAM 설정 쓰기 (백업 후)")
    sp.add_argument("--new-serial", action="store_true", help="기존 BJ 시리얼이 있어도 새로 발급")
    sp.add_argument("--dry-run", action="store_true", help="쓰지 않고 결과만 보기")
    sp.add_argument("--force", action="store_true", help="내용이 같아도 다시 쓰기")
    sp.add_argument("--note", default="", help="제작 이력에 남길 메모")
    sp.set_defaults(func=cmd_eeprom_write)
    sp = e.add_parser("verify", parents=[common, dev, eeimg], help="설정이 맞는지 확인")
    sp.set_defaults(func=cmd_eeprom_verify)
    sp = e.add_parser("erase", parents=[common, dev], help="지우기 (공장 기본값으로)")
    sp.set_defaults(func=cmd_eeprom_erase)
    sp = e.add_parser("build", parents=[common, eeimg], help="장치 없이 이미지만 만들기")
    sp.add_argument("--out", help="저장할 .bin 파일")
    sp.set_defaults(func=cmd_eeprom_build)

    h = sub.add_parser("hpm", help="HPM5361 JTAG (OpenOCD + hpm_sdk)").add_subparsers(dest="action", required=True)
    for name, hlp in (("debug", "GDB 서버 실행"), ("flash", "펌웨어 쓰기 후 실행"), ("scan", "JTAG 체인 확인")):
        sp = h.add_parser(name, parents=[common, ocd], help=hlp)
        sp.add_argument("--hpm-sdk", help="hpm_sdk 경로 (기본: HPM_SDK_BASE)")
        sp.add_argument("--soc", default=oc.DEFAULT_HPM_SOC, help=f"soc/ 설정 (기본 {oc.DEFAULT_HPM_SOC})")
        sp.add_argument("--board", default=oc.DEFAULT_HPM_BOARD,
                        help=f"boards/ 설정 (기본 {oc.DEFAULT_HPM_BOARD}, none이면 생략)")
        if name == "flash":
            sp.add_argument("image", help="ELF/HEX/BIN 파일")
        sp.set_defaults(func=cmd_hpm, action=name)

    s = sub.add_parser("swd", help="ARM Cortex-M SWD (OpenOCD)").add_subparsers(dest="action", required=True)
    for name, hlp in (("debug", "GDB 서버 실행"), ("flash", "펌웨어 쓰기 후 실행"), ("scan", "접속 확인")):
        sp = s.add_parser(name, parents=[common, ocd], help=hlp)
        sp.add_argument("target", help="OpenOCD 타깃 설정, 예: target/stm32f4x.cfg")
        if name == "flash":
            sp.add_argument("image", help="ELF/HEX/BIN 파일")
        sp.set_defaults(func=cmd_swd, action=name)

    x = sub.add_parser("esp32", help="ESP32 다운로드 (채널 B UART)").add_subparsers(dest="action", required=True)
    sp = x.add_parser("port", parents=[common], help="UART 포트 이름 출력")
    sp.set_defaults(func=cmd_esp32, action="port", esptool_args=[])
    sp = x.add_parser("flash", parents=[common], help="esptool 실행 (-- 뒤 인자를 그대로 전달)")
    sp.add_argument("--baud", type=int, default=921600)
    sp.add_argument("esptool_args", nargs=argparse.REMAINDER)
    sp.set_defaults(func=cmd_esp32, action="flash")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    out = Out(getattr(args, "json", False))
    for attr, default in (("yes", False), ("any", False), ("print_cmd", False), ("usb_path", None)):
        if not hasattr(args, attr):
            setattr(args, attr, default)
    try:
        return args.func(args, out)
    except BaramError as exc:
        if out.json:
            print(json.dumps({"ok": False, "error": str(exc), "hint": exc.hint}, ensure_ascii=False, indent=2))
        else:
            print(f"오류: {exc}", file=sys.stderr)
            if exc.hint:
                print(f"  → {exc.hint}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
