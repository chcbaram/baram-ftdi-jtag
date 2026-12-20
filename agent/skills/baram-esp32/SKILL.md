---
name: baram-esp32
description: BARAM-FTDI-JTAG의 채널 B UART(CN2·H5 ESP32 헤더)로 ESP32에 펌웨어를 내려받는다. DTR/RTS 자동 리셋 사용. esptool, ESP-IDF, PlatformIO에서 쓸 포트 찾기에도 사용.
---

# ESP32 다운로드 (BARAM-FTDI-JTAG 채널 B)

## 도구 위치와 준비

- 실행 파일: `${CLAUDE_PLUGIN_ROOT}/software/tools/baram.py` (이 저장소 안에서는 `software/tools/baram.py`). 아래에서는 `baram.py`로 줄여 쓴다.
- Python 3.9+ 필요. `ModuleNotFoundError`가 나면 사용자에게 알리고 `python3 -m pip install -r <루트>/software/tools/requirements.txt`를 실행한다(가상환경이 있으면 그 안에).
- 결과를 읽을 때는 항상 `--json`을 붙인다. `ok:false`면 `error`와 `hint`를 사용자에게 그대로 전한다.
- 보드가 여러 대면 `-s <시리얼>`로 지정한다. 어느 보드인지 추측하지 말고 `baram.py list --json` 결과를 보여 주고 묻는다.

## 연결 전 확인

- CN2(6핀) 또는 H5(7핀)에 연결. TX/RX는 **타깃 기준** 표기라 그대로 연결(크로스 불필요).
- ESP 보드를 USB로 따로 전원 공급 중이면 5V 선은 빼고, SW1은 OFF.

## 명령

- 포트 찾기: `baram.py esp32 port --json` → `port.device`를 ESP-IDF(`idf.py -p <포트> flash`)나 PlatformIO(`upload_port`)에 넘긴다.
- esptool로 직접: `baram.py esp32 flash --json -- --chip esp32 write_flash 0x0 firmware.bin`
  (`--` 뒤는 esptool 인자 그대로. 칩 종류와 오프셋은 사용자 프로젝트 기준으로 확인)
- 속도 기본 921600. 실패하면 `--baud 460800`.

## 문제 해결

- "Failed to connect" / 다운로드 모드 진입 실패: 사용자에게 **BOOT를 누른 채 EN을 눌렀다 떼고** 다시 실행해 달라고 한다.
- 포트가 두 개 보이면 채널 B(macOS 끝자리 1/B, Linux if01)가 UART다. 도구가 자동으로 고른다.
