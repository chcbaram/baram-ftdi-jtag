---
name: baram-eeprom
description: BARAM-FTDI-JTAG(FT2232HL 0403:6010) 보드의 EEPROM을 읽고, 백업하고, 제품명·시리얼·채널 모드를 설정하거나 검증한다. 새로 조립한 보드 설정, "Dual RS232-HS"로 잡히는 보드, 시리얼 번호 부여, 채널 A가 COM 포트로 잡히는 문제에 사용.
---

# BARAM-FTDI-JTAG EEPROM 설정

## 도구 위치와 준비

- 실행 파일: `${CLAUDE_PLUGIN_ROOT}/software/tools/baram.py` (이 저장소 안에서는 `software/tools/baram.py`). 아래에서는 `baram.py`로 줄여 쓴다.
- Python 3.9+ 필요. `ModuleNotFoundError`가 나면 사용자에게 알리고 `python3 -m pip install -r <루트>/software/tools/requirements.txt`를 실행한다(가상환경이 있으면 그 안에).
- 결과를 읽을 때는 항상 `--json`을 붙인다. `ok:false`면 `error`와 `hint`를 사용자에게 그대로 전한다.
- 보드가 여러 대면 `-s <시리얼>`로 지정한다. 어느 보드인지 추측하지 말고 `baram.py list --json` 결과를 보여 주고 묻는다.

## 설정값 (바꾸지 않는다)

VID/PID 0403:6010 유지 · 제조사 BARAM · 제품명 BARAM-FTDI-JTAG · 채널 A 245 FIFO + D2XX(MPSSE용) · 채널 B UART + VCP · bus powered 100 mA · HW 리비전 태그 R1.0.
시리얼은 기록 시각(UTC) `BJYYMMDDHHMMSS`로 자동 발급된다. 이미 BJ 시리얼이 있으면 유지된다.

## 순서

1. `baram.py list --json` — 대상 보드 확인. EEPROM이 비어 있으면 product가 "Dual RS232-HS"이고 serial이 없다.
2. `baram.py eeprom read --json` — 현재 내용 확인과 백업(자동).
3. `baram.py eeprom write --dry-run --json` — 쓸 내용을 사용자에게 요약해 보여 준다.
4. **사용자 확인을 받은 뒤에만** `baram.py eeprom write --yes --json`. 결과의 `backup` 경로를 알려 준다.
5. 사용자에게 USB를 뽑았다 다시 꽂아 달라고 한 뒤 `baram.py eeprom verify --json`과 `baram.py list --json`으로 확인한다.

## 규칙

- `write`, `erase`는 사용자 확인 없이 실행하지 않는다. `--new-serial`, `--set-serial`도 사용자가 원할 때만.
- VID/PID를 바꾸지 않는다(macOS·Windows에서 UART 드라이버가 안 붙는다).
- 검증 실패 시 백업 파일 경로를 알려 주고 멈춘다.
- 쓰기 후 이력은 `software/eeprom/serials.csv`(저장소) 또는 `~/.baram-ftdi-jtag/`(플러그인 설치)에 남는다.
- Linux 권한 오류: `software/setup/udev/99-baram-jtag.rules` 설치 안내. Windows: Zadig로 Interface 0을 WinUSB로 바꾸거나 `docs/windows-ft-prog.md`(FT_PROG) 안내.
