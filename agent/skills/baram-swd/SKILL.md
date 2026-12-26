---
name: baram-swd
description: BARAM-FTDI-JTAG의 SWD 커넥터(CN3)로 ARM Cortex-M 타깃(STM32 등)을 OpenOCD로 접속·플래시·디버그한다.
---

# ARM SWD (BARAM-FTDI-JTAG CN3)

## 도구 위치와 준비

- 실행 파일: `${CLAUDE_PLUGIN_ROOT}/software/tools/baram.py` (이 저장소 안에서는 `software/tools/baram.py`). 아래에서는 `baram.py`로 줄여 쓴다.
- Python 3.9+ 필요. `ModuleNotFoundError`가 나면 사용자에게 알리고 `python3 -m pip install -r <루트>/software/tools/requirements.txt`를 실행한다(가상환경이 있으면 그 안에).
- 결과를 읽을 때는 항상 `--json`을 붙인다. `ok:false`면 `error`와 `hint`를 사용자에게 그대로 전한다.
- 보드가 여러 대면 `-s <시리얼>`로 지정한다. 어느 보드인지 추측하지 말고 `baram.py list --json` 결과를 보여 주고 묻는다.

## 연결 전 확인

- CN3(6핀 1.25mm: 3V3, SWDIO, SWCLK, GND, RX, TX. R1.1은 5번 TX, 6번 RX). CN1(JTAG)는 빼 둔다.
- 리셋 핀이 없으므로 소프트웨어 리셋만 쓴다.
- 타깃 칩에 맞는 OpenOCD 타깃 설정을 **사용자에게 확인**한다(예: `target/stm32f4x.cfg`, `target/stm32g4x.cfg`, `target/rp2040.cfg`). 추측해서 플래시하지 않는다.

## 명령

- 접속 확인: `baram.py swd scan target/<칩>.cfg --json`
- 플래시: `baram.py swd flash target/<칩>.cfg <펌웨어.elf> --json` (bin이면 `--address`)
- GDB 서버: `baram.py swd debug target/<칩>.cfg` (백그라운드, `localhost:3333`)

## 문제 해결

- "Error connecting DP": 배선, 타깃 전원(SW1), 속도(`-c "adapter speed 1000"`) 순으로 확인.
- 이 보드에서 pyOCD는 지원하지 않는다. probe-rs는 FTDI SWD를 지원하지 않는다.
