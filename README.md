# BARAM-FTDI-JTAG

FT2232HL 한 칩으로 HPM5361(RISC-V) JTAG 디버깅, ARM SWD, 타깃 UART, ESP32 자동 다운로드까지 처리하는 USB 디버거 보드입니다.
이 저장소에는 회로도와 함께, 보드를 쓰는 데 필요한 **EEPROM 설정 도구**, **OpenOCD 설정 파일**, **Claude Code 플러그인**이 들어 있습니다.

<a href="docs/images/board.jpg"><img src="docs/images/board.jpg" width="480" alt="BARAM-FTDI-JTAG R1.0 보드. 왼쪽 USB-C, 가운데 FT2232HL, 위쪽 ESP32 7핀 헤더와 6핀 커넥터, 오른쪽 SWD와 JTAG 커넥터, 아래쪽 타깃 전원 스위치(3V3_O)"></a>

| 위치 | 구성 |
|---|---|
| 왼쪽 | USB-C, PWR LED |
| 위쪽 | ACT·USR LED, EN·BOOT 버튼, ESP32 7핀 헤더(H5), ESP32 6핀 커넥터(CN2) |
| 오른쪽 | SWD 6핀(CN3), JTAG 10핀(CN1) |
| 아래쪽 | 타깃 전원 스위치 3V3_O (OFF / ON) |

- 보드 설명(블록도, 커넥터 핀맵, 동작 원리): <https://claude.ai/artifact/L26kGEZwMS9H4k7LvTErBG>
- 회로도: [hardware/SCH_SCH-JTAG-LIGHT_2026-12-20.pdf](hardware/SCH_SCH-JTAG-LIGHT_2026-12-20.pdf)

## 커넥터 핀맵

<a href="docs/images/pinout.svg"><img src="docs/images/pinout.svg" width="900" alt="BARAM-FTDI-JTAG R1.0 커넥터 핀맵. 위쪽 H5·CN2 ESP32, 오른쪽 CN3 SWD와 CN1 JTAG, 신호 종류별 색 구분"></a>

`T_TX`/`T_RX`는 **타깃 기준** 이름입니다. 타깃의 TX를 `T_TX`에, RX를 `T_RX`에 그대로 연결하면 되고 크로스 케이블은 필요 없습니다. UART는 채널 B 하나를 모든 커넥터가 함께 씁니다. `3V3` 핀은 SW1(3V3_O)을 거친 타깃용 3.3V이고, `5V` 핀은 USB VBUS 직결입니다.

<table>
<tr><th>CN1 · JTAG (1.25mm 10핀)</th><th>CN3 · SWD (1.25mm 6핀)</th><th>H5 · ESP32 (2.54mm 1×7)</th><th>CN2 · ESP32 (1.25mm 6핀)</th></tr>
<tr valign="top"><td>

| 핀 | 신호 |
|---|---|
| 1 | 3V3 |
| 2 | TDO |
| 3 | TDI |
| 4 | TCK |
| 5 | TMS |
| 6 | TRST |
| 7 | T_RX |
| 8 | T_TX |
| 9, 10 | GND |

</td><td>

| 핀 | 신호 |
|---|---|
| 1 | 3V3 |
| 2 | SWDIO\* |
| 3 | SWCLK |
| 4 | GND |
| 5 | T_RX |
| 6 | T_TX |

</td><td>

| 핀 | 신호 |
|---|---|
| 1 | 5V |
| 2 | 3V3 |
| 3 | GND |
| 4 | T_TX |
| 5 | T_RX |
| 6 | EN |
| 7 | BOOT |

</td><td>

| 핀 | 신호 |
|---|---|
| 1 | 5V |
| 2 | GND |
| 3 | T_TX |
| 4 | T_RX |
| 5 | EN |
| 6 | BOOT |

</td></tr>
</table>

- CN1은 HPM5361 타깃 보드의 J1(Molex 53261-1071)과 같은 핀맵이라 1:1 케이블로 연결합니다. JTAG(CN1)와 SWD(CN3)는 신호를 공유하므로 한 번에 하나만 연결합니다.
- \* R1.0 실크에는 CN3 2번(SWDIO) 표기가 빠져 있습니다. 회로도 기준으로 SWDIO는 TDO 넷(ADBUS2 + 버퍼 U3)에, SWCLK는 TCK에 연결됩니다.
- 핀맵 그림은 [docs/images/gen_pinout.py](docs/images/gen_pinout.py)로 만듭니다. 핀을 고치면 이 스크립트와 위 표를 함께 고칩니다.

## R1.0 알려진 사항

| 항목 | 내용 | 대응 |
|---|---|---|
| ACT·USR LED가 희미하게 켜짐 | USB를 꽂은 직후 ACBUS4·ACBUS5가 내부 풀업(약 75kΩ) 입력 상태라 LED에 약 20µA가 흐릅니다. OpenOCD를 한 번 실행하면 핀이 Low로 고정되어 꺼집니다. 동작에는 영향 없음 | 다음 리비전에서 LED 선마다 GND로 10kΩ 풀다운 추가 |
| CN3(SWD) 2번 실크 누락 | 6핀인데 실크 표기는 5개(TX RX GND TCK 3V3)이고 2번 SWDIO가 빠져 있습니다 | 다음 리비전 실크에 SWDIO 추가 |

## 폴더 구성

```
hardware/                 회로도
software/
  tools/baram.py          모든 작업을 하는 명령줄 도구 (macOS·Linux·Windows 공통)
  openocd/interface/      OpenOCD 설정: baram-jtag.cfg, baram-swd.cfg
  eeprom/                 ftdi_eeprom용 대체 설정, 제작 이력(serials.csv)
  setup/udev/             Linux 권한 규칙
  setup/vscode/           VS Code(Cortex-Debug) launch.json 예제
  tests/                  장치 없이 도는 테스트
docs/                     수동 절차 (Windows FT_PROG), 보드 사진·핀맵 그림
agent/skills/             Claude Code 스킬
.claude-plugin/           Claude Code 플러그인 정의
```

## 설치

Python 3.9 이상이 필요합니다.

```sh
python3 -m pip install -r software/tools/requirements.txt
```

`pyusb`, `libusb-package`(libusb DLL 포함), `pyserial`, `esptool`이 설치됩니다. 디버깅에는 OpenOCD 0.12 이상이 필요합니다.

| OS | OpenOCD | 드라이버 |
|---|---|---|
| macOS | `brew install open-ocd` | 필요 없음 |
| Linux | `sudo apt install openocd` | `sudo cp software/setup/udev/99-baram-jtag.rules /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger` |
| Windows | [xPack OpenOCD](https://xpack-dev-tools.github.io/openocd-xpack/)를 받아 PATH에 추가 | [Zadig](https://zadig.akeo.ie/)에서 Options → List All Devices → **Interface 0만** WinUSB로 교체. Interface 1(UART)은 FTDI 드라이버 그대로 |

Windows에서는 명령의 `python3`를 `python` 또는 `py`로 바꿔 쓰면 됩니다.

## 1. 보드 확인

```sh
python3 software/tools/baram.py list
```

EEPROM이 비어 있는 새 보드는 `Dual RS232-HS`로 보입니다. 비어 있어도 기본값(0403:6010, 두 채널 모두 시리얼 포트)으로 동작하므로 OpenOCD와 UART는 바로 쓸 수 있습니다(OpenOCD는 `--any` 필요).

## 2. EEPROM 설정

```sh
python3 software/tools/baram.py eeprom write --dry-run   # 쓸 내용 미리보기
python3 software/tools/baram.py eeprom write             # 백업 후 쓰기, 다시 읽어 검증
# USB를 뽑았다 다시 꽂은 뒤
python3 software/tools/baram.py eeprom verify
```

쓰는 내용:

| 항목 | 값 | 이유 |
|---|---|---|
| VID / PID | 0403 / 6010 (변경 안 함) | 세 OS 모두 기본 드라이버가 바로 붙음 |
| 제조사 / 제품명 | `BARAM` / `BARAM-FTDI-JTAG` | 상위 프로그램이 이 보드를 구분하는 기준 |
| 시리얼 | `BJ` + 기록 시각(UTC) `YYMMDDHHMMSS` | 예: `BJ261220093045`. 번호표 없이도 겹치지 않고 제작일을 알 수 있음 |
| 채널 A | 245 FIFO, D2XX | MPSSE(JTAG/SWD)용. COM 포트로 잡히지 않음 |
| 채널 B | RS232 UART, VCP | 타깃 콘솔·ESP32 다운로드용 시리얼 포트 |
| 전원 | Bus powered, 100 mA | |
| HW 리비전 | `R1.0` (EEPROM 빈 영역) | `eeprom read`로 확인 |

- 쓰기 전 내용은 `software/eeprom/backup/`에 자동으로 백업됩니다. 쓴 시리얼은 `software/eeprom/serials.csv`에 한 줄씩 남습니다(제작 이력용, 고유성과는 무관).
- 이미 `BJ` 시리얼이 있는 보드를 다시 쓰면 시리얼은 유지됩니다. 새로 받으려면 `--new-serial`, 직접 정하려면 `--set-serial`.
- 원래대로 되돌리기: `python3 software/tools/baram.py eeprom erase`
- 생성 이미지는 libftdi `ftdi_eeprom`의 결과와 바이트 단위로 같습니다(HW 리비전 태그 제외). `software/eeprom/ftdi_eeprom/baram-jtag.conf`를 그대로 써도 됩니다.
- Windows에서 FT_PROG로 하려면 [docs/windows-ft-prog.md](docs/windows-ft-prog.md)를 보세요.

### VID/PID를 바꾸지 않는 이유

pid.codes(VID 0x1209) 같은 오픈소스용 VID로 바꾸면 macOS(AppleUSBFTDI)와 Windows(FTDI VCP)의 기본 드라이버가 붙지 않아 채널 B UART를 쓸 수 없습니다. 그래서 FTDI 기본 VID/PID를 유지하고, 제품명과 시리얼로 구분합니다.

- OpenOCD: 설정 파일이 `ftdi device_desc "BARAM-FTDI-JTAG"`로 이 보드만 엽니다.
- Linux: udev 규칙이 `/dev/baram-uart-<시리얼>` 링크를 만듭니다.
- 프로그램에서: VID:PID가 0403:6010이고 USB 제품 문자열이 `BARAM-FTDI-JTAG`인 장치를 찾으면 됩니다.

## 3. HPM5361 디버깅 (JTAG, CN1)

[hpm_sdk](https://github.com/hpmicro/hpm_sdk)가 필요합니다. `HPM_SDK_BASE` 환경변수를 설정하거나 `--hpm-sdk`로 경로를 넘깁니다.

```sh
python3 software/tools/baram.py hpm scan                 # JTAG 체인·IDCODE 확인
python3 software/tools/baram.py hpm flash build/app.elf  # 플래시 후 실행
python3 software/tools/baram.py hpm debug                # GDB 서버 (localhost:3333)
```

- 기본 설정 파일은 `soc/hpm5300.cfg`, `boards/hpm5300evk.cfg`입니다. 보드가 다르면 `--soc`, `--board`로 바꿉니다.
- 실제 실행할 openocd 명령만 보려면 `--print-cmd`를 붙입니다.
- 직접 쓰려면: `openocd -s $HPM_SDK_BASE/boards/openocd -f software/openocd/interface/baram-jtag.cfg -f soc/hpm5300.cfg -f boards/hpm5300evk.cfg`
- 핀 배치가 hpm_sdk의 `probes/ft2232.cfg`와 같아서 그 파일도 그대로 동작합니다. `baram-jtag.cfg`는 ACT·USR LED와 보드 선택 기능이 더해진 버전입니다.
- USR LED: OpenOCD telnet(포트 4444)에서 `ftdi set_signal LED2 1`

## 4. ARM 디버깅 (SWD, CN3)

```sh
python3 software/tools/baram.py swd scan  target/stm32f4x.cfg
python3 software/tools/baram.py swd flash target/stm32f4x.cfg build/firmware.elf
python3 software/tools/baram.py swd debug target/stm32f4x.cfg
```

리셋 핀이 없으므로 소프트웨어 리셋을 씁니다. JTAG(CN1)와 SWD(CN3)는 신호를 공유하므로 한 번에 하나만 연결합니다.

- 확인된 타깃: STM32H5 (Cortex-M33, DPIDR `0x6ba02477`).
- Homebrew OpenOCD 0.12.0에는 `target/stm32h5x.cfg`가 없습니다. STM32H5를 플래시하려면 이 설정이 들어 있는 최신 OpenOCD(xPack 0.12.0+dev 이후, 또는 소스 빌드)를 쓰세요. 접속 확인만 할 때는 아래처럼 일반 Cortex-M33 설정으로도 됩니다.
  ```tcl
  source [find target/swj-dp.tcl]
  swj_newdap stm32h5 cpu -expected-id 0
  dap create stm32h5.dap -chain-position stm32h5.cpu
  target create stm32h5.cpu cortex_m -dap stm32h5.dap -ap-num 1
  ```

## 5. ESP32 다운로드 (채널 B, CN2·H5)

```sh
python3 software/tools/baram.py esp32 port      # UART 포트 이름 (idf.py -p, PlatformIO upload_port에 사용)
python3 software/tools/baram.py esp32 flash -- --chip esp32 write_flash 0x0 firmware.bin
```

DTR/RTS 자동 리셋으로 버튼 없이 다운로드 모드에 들어갑니다. 안 되면 BOOT를 누른 채 EN을 눌렀다 떼고 다시 실행합니다.

## 6. VS Code

[software/setup/vscode/launch.json](software/setup/vscode/launch.json)을 펌웨어 프로젝트의 `.vscode/launch.json`에 복사합니다. Cortex-Debug 확장과 환경변수 `BARAM_JTAG_ROOT`(이 저장소 경로), `HPM_SDK_BASE`가 필요합니다.

## 여러 보드를 함께 쓸 때

모든 명령에 `-s <시리얼>`을 붙이면 해당 보드만 씁니다. OpenOCD를 직접 쓸 때는 환경변수 `BARAM_SERIAL=<시리얼>`을 설정합니다.

## Claude Code에서 쓰기

이 저장소는 Claude Code 플러그인이기도 합니다. Claude가 보드 찾기, EEPROM 설정, 플래시, 디버그 서버 실행을 대신할 수 있습니다.

- **이 저장소에서**: 폴더를 열면 `.claude/settings.json`이 플러그인을 켜자고 제안합니다. `CLAUDE.md`에 보드 정보와 안전 규칙이 있습니다.
- **다른 펌웨어 저장소에서**:
  ```
  /plugin marketplace add chcbaram/baram-ftdi-jtag
  /plugin install baram-ftdi-jtag@baram
  ```
  이후 "보드 EEPROM 설정해줘", "이 ELF를 HPM5361에 올려줘", "ESP32 포트 찾아서 플래시해줘"처럼 요청하면 됩니다.

스킬: `baram-eeprom`, `baram-hpm-debug`, `baram-swd`, `baram-esp32`. 모든 명령은 `--json` 출력을 지원하고, EEPROM 쓰기처럼 되돌리기 어려운 작업은 사용자 확인 후에만 진행하도록 되어 있습니다. 다른 에이전트를 위한 안내는 [AGENTS.md](AGENTS.md)에 있습니다.

## 테스트

```sh
python3 -m unittest discover -s software/tests
```

## 라이선스

[MIT](LICENSE)
