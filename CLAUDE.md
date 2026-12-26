# BARAM-FTDI-JTAG 저장소 지침

FT2232HL 한 칩으로 JTAG(HPM5361, RISC-V)·SWD(ARM)·UART·ESP32 자동 다운로드를 하는 USB 디버거 보드의 호스트 도구 저장소다.

## 구성

- `hardware/` 회로도 PDF (R1.0 라이트, SCH-JTAG-LIGHT), EasyEDA Pro 프로젝트 `BARAM-FTDI-JTAG/`와 JLCPCB 주문 파일 `production/` (R1.1. CN3 5번 = T_TX, 6번 = T_RX로 R1.0과 반대)
- `software/tools/baram.py` 모든 작업의 단일 진입점 (macOS·Linux·Windows 공통 Python)
- `software/openocd/interface/` OpenOCD 인터페이스 설정 (`baram-jtag.cfg`, `baram-swd.cfg`)
- `software/eeprom/` libftdi용 대체 설정, 제작 이력 `serials.csv`, 백업(`backup/`, git 제외)
- `software/setup/` Linux udev 규칙, VS Code launch.json 예제
- `software/tests/` 장치 없이 도는 단위 테스트
- `agent/skills/` Claude Code 스킬 (플러그인 `baram-ftdi-jtag`로 배포)
- `docs/` 수동 절차 문서

## 명령

| 작업 | 명령 |
|---|---|
| 보드·포트 목록 | `python3 software/tools/baram.py list --json` |
| EEPROM 읽기·백업 | `python3 software/tools/baram.py eeprom read --json` |
| EEPROM 쓰기 미리보기 | `python3 software/tools/baram.py eeprom write --dry-run --json` |
| EEPROM 쓰기 | `python3 software/tools/baram.py eeprom write --yes --json` (사용자 확인 후) |
| EEPROM 검증 | `python3 software/tools/baram.py eeprom verify --json` |
| HPM5361 체인 확인 | `python3 software/tools/baram.py hpm scan --json` |
| HPM5361 플래시 | `python3 software/tools/baram.py hpm flash app.elf --json` |
| SWD | `python3 software/tools/baram.py swd scan target/stm32f4x.cfg --json` |
| ESP32 포트 | `python3 software/tools/baram.py esp32 port --json` |
| 테스트 | `python3 -m unittest discover -s software/tests` |

## 핀 할당 (채널 A, OpenOCD 비트)

ADBUS0 TCK 0x0001 · ADBUS1 TDI 0x0002 · ADBUS2 TDO 0x0004 · ADBUS3 TMS 0x0008 · ADBUS4 SWDIO 버퍼 /OE 0x0010(R10 풀업, 기본 꺼짐) · ACBUS1 TRST 0x0200 · ACBUS2 TRST 버퍼 /OE 0x0400(R14 풀다운, 기본 켜짐) · ACBUS4 ACT LED 0x1000 · ACBUS5 USR LED 0x2000.
채널 B: BDBUS0 TXD, BDBUS1 RXD, BDBUS2 RTS#, BDBUS4 DTR# (ESP32 자동 리셋). EEPROM 93LC66B.

## 안전 규칙

- EEPROM `write`/`erase`는 사용자 확인을 받은 뒤에만 `--yes`로 실행한다. 도구가 쓰기 전에 자동 백업한다.
- VID/PID(0403:6010)를 바꾸지 않는다. 보드 식별은 제품명 `BARAM-FTDI-JTAG`과 시리얼 `BJYYMMDDHHMMSS`(UTC 기록 시각)로 한다.
- 타깃에 연결하기 전에 타깃 전원 스위치 SW1 상태(자체 전원이면 OFF)를 사용자에게 확인한다.
- 보드가 여러 대면 추측하지 말고 `-s <시리얼>`을 사용자와 정한다.
- 핀 할당이나 OpenOCD 비트를 바꾸면 `hardware/`의 회로도와 대조하고 README의 표도 함께 고친다.
