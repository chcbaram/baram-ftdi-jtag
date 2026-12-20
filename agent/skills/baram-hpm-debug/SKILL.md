---
name: baram-hpm-debug
description: BARAM-FTDI-JTAG로 HPMicro HPM5361(HPM5300 계열, RISC-V)을 JTAG 디버그·플래시한다. OpenOCD GDB 서버 실행, ELF 플래시, JTAG 체인(IDCODE) 진단에 사용. hpm_sdk(HPM_SDK_BASE) 필요.
---

# HPM5361 JTAG 디버그 (BARAM-FTDI-JTAG)

## 도구 위치와 준비

- 실행 파일: `${CLAUDE_PLUGIN_ROOT}/software/tools/baram.py` (이 저장소 안에서는 `software/tools/baram.py`). 아래에서는 `baram.py`로 줄여 쓴다.
- Python 3.9+ 필요. `ModuleNotFoundError`가 나면 사용자에게 알리고 `python3 -m pip install -r <루트>/software/tools/requirements.txt`를 실행한다(가상환경이 있으면 그 안에).
- 결과를 읽을 때는 항상 `--json`을 붙인다. `ok:false`면 `error`와 `hint`를 사용자에게 그대로 전한다.
- 보드가 여러 대면 `-s <시리얼>`로 지정한다. 어느 보드인지 추측하지 말고 `baram.py list --json` 결과를 보여 주고 묻는다.

## 연결 전 확인 (사용자에게 묻기)

- CN1(10핀 1.25mm)에 1:1 케이블로 연결했는지. JTAG(CN1)와 SWD(CN3)는 신호를 공유하므로 하나만 연결.
- 타깃 전원: 타깃이 자체 전원이면 보드의 SW1을 **OFF**. 디버거가 3.3V를 공급하려면 ON.
- `HPM_SDK_BASE`가 없으면 hpm_sdk 경로를 묻고 `--hpm-sdk`로 넘긴다.

## 명령

- 진단: `baram.py hpm scan --json` — 출력에서 IDCODE와 `targets` 상태를 확인한다.
- 플래시: `baram.py hpm flash <펌웨어.elf> --json` (bin이면 `--address 0x80000000`처럼 주소 지정. 주소는 사용자 프로젝트에서 확인)
- GDB 서버: `baram.py hpm debug` — 계속 실행되는 프로세스이므로 백그라운드로 띄우고, GDB는 `localhost:3333`에 접속.
- 기본값은 `--soc hpm5300.cfg --board hpm5300evk.cfg`. 사용자 보드에 맞는 파일이 다르면 `$HPM_SDK_BASE/boards/openocd/` 아래 목록을 보여 주고 고르게 한다.
- 실행 없이 명령만 보려면 `--print-cmd`.

## 문제 해결

- "unable to open ftdi device" + 제품명 관련: EEPROM 미설정 보드다. `--any`를 붙이거나 baram-eeprom 스킬로 먼저 설정.
- IDCODE가 0x00000000 / 0xffffffff: 케이블·타깃 전원·SW1 상태 확인, `--print-cmd`로 속도 확인 후 openocd `-c "adapter speed 1000"` 수준으로 낮춰 재시도.
- Windows "LIBUSB_ERROR_NOT_SUPPORTED": Zadig로 Interface 0을 WinUSB로.
- 핀맵·LED: ACT LED는 OpenOCD 통신 중 깜빡이고, USR LED는 telnet에서 `ftdi set_signal LED2 1`.
