"""OpenOCD 실행 파일 찾기와 명령 조립. macOS·Linux·Windows 공통."""

from __future__ import annotations

import glob
import os
import shutil
from typing import Optional

from baram_eeprom import BaramError, software_dir

INTERFACE_DIR = os.path.join(software_dir(), "openocd", "interface")
JTAG_CFG = os.path.join(INTERFACE_DIR, "baram-jtag.cfg")
SWD_CFG = os.path.join(INTERFACE_DIR, "baram-swd.cfg")

DEFAULT_HPM_SOC = "hpm5300.cfg"
DEFAULT_HPM_BOARD = "hpm5300evk.cfg"


def tcl_path(path: str) -> str:
    """OpenOCD(Tcl)에 넘길 경로. Windows 역슬래시를 슬래시로 바꾼다."""
    return os.path.abspath(path).replace("\\", "/")


def find_openocd() -> str:
    """OPENOCD 환경변수 > PATH > hpm_sdk 옆에 설치된 OpenOCD 순서로 찾는다."""
    env = os.environ.get("OPENOCD")
    if env:
        if os.path.isfile(env) or shutil.which(env):
            return env
        raise BaramError(f"OPENOCD={env} 파일이 없습니다")
    found = shutil.which("openocd")
    if found:
        return found
    sdk = os.environ.get("HPM_SDK_BASE")
    if sdk:
        base = os.path.dirname(os.path.abspath(sdk))
        exe = "openocd.exe" if os.name == "nt" else "openocd"
        for pattern in (f"{base}/*/bin/{exe}", f"{base}/*/*/bin/{exe}", f"{base}/*/*/*/bin/{exe}"):
            hits = sorted(glob.glob(pattern))
            if hits:
                return hits[0]
    raise BaramError(
        "openocd를 찾지 못했습니다",
        "macOS: brew install open-ocd / Linux: apt install openocd / Windows: xPack OpenOCD 설치 후 PATH에 추가 "
        "(또는 OPENOCD 환경변수에 실행 파일 경로 지정)",
    )


def hpm_sdk_openocd_dir(sdk: Optional[str]) -> str:
    sdk = sdk or os.environ.get("HPM_SDK_BASE")
    if not sdk:
        raise BaramError("HPM_SDK_BASE가 설정되지 않았습니다", "--hpm-sdk <경로> 또는 HPM_SDK_BASE 환경변수를 지정하세요")
    path = os.path.join(sdk, "boards", "openocd")
    if not os.path.isdir(path):
        raise BaramError(f"{path} 폴더가 없습니다", "HPM_SDK_BASE가 hpm_sdk 최상위 폴더인지 확인하세요")
    return path


def env_for(serial: Optional[str], any_board: bool) -> dict:
    env = os.environ.copy()
    if serial:
        env["BARAM_SERIAL"] = serial
    if any_board:
        env["BARAM_ANY"] = "1"
    return env


def hpm_args(sdk: Optional[str], soc: str, board: Optional[str]) -> list[str]:
    d = hpm_sdk_openocd_dir(sdk)
    args = ["-s", tcl_path(d), "-f", tcl_path(JTAG_CFG), "-f", f"soc/{soc}"]
    if board:
        board_path = os.path.join(d, "boards", board)
        if not os.path.isfile(board_path):
            raise BaramError(f"보드 설정 {board_path}가 없습니다", "--board로 hpm_sdk/boards/openocd/boards/ 안의 파일 이름을 지정하세요")
        args += ["-f", f"boards/{board}"]
    soc_path = os.path.join(d, "soc", soc)
    if not os.path.isfile(soc_path):
        raise BaramError(f"SoC 설정 {soc_path}가 없습니다", "--soc로 hpm_sdk/boards/openocd/soc/ 안의 파일 이름을 지정하세요")
    return args


def swd_args(target: str) -> list[str]:
    # target은 OpenOCD 기본 스크립트(target/stm32f4x.cfg) 또는 파일 경로
    t = tcl_path(target) if os.path.isfile(target) else target
    return ["-f", tcl_path(SWD_CFG), "-f", t]


def program_cmd(image: str, address: Optional[str] = None) -> str:
    if not os.path.isfile(image):
        raise BaramError(f"펌웨어 파일이 없습니다: {image}")
    addr = f" {address}" if address else ""
    return f"init; reset halt; program {{{tcl_path(image)}}} verify{addr}; reset run; shutdown"
