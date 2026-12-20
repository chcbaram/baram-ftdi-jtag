# Windows에서 FT_PROG로 EEPROM 설정하기

`python software/tools/baram.py eeprom write`를 쓸 수 없을 때 쓰는 수동 방법입니다. 결과는 같습니다(HW 리비전 태그만 빠집니다).

1. FTDI 홈페이지에서 FT_PROG를 받아 설치하고 보드를 USB로 연결합니다.
2. **Scan and Parse**(돋보기, F5)를 누릅니다. EEPROM 종류(93C66)는 자동으로 읽습니다.
3. **USB Device Descriptors**: VID/PID는 0403 / 6010 그대로 둡니다.
4. **USB String Descriptors**
   - Manufacturer: `BARAM`
   - Product Description: `BARAM-FTDI-JTAG`
   - Serial Number: `BJ` + 지금 UTC 시각 `YYMMDDHHMMSS` (예: `BJ261220093045`). **Auto Generate Serial No는 끕니다.**
5. **Hardware Specific → Port A**: Hardware = **245 FIFO**, Driver = **D2XX Direct**
6. **Hardware Specific → Port B**: Hardware = **RS232 UART**, Driver = **Virtual COM Port**
7. **Power**: Bus Powered, Max Bus Power 100 mA
8. **Program**(번개 아이콘, Ctrl+P)으로 쓰고 USB를 뽑았다 다시 꽂습니다.
9. 장치 관리자에 COM 포트가 하나(채널 B)만 보이면 성공입니다.
10. OpenOCD를 쓰려면 Zadig에서 **Options → List All Devices**, `BARAM-FTDI-JTAG (Interface 0)`을 골라 **WinUSB**로 바꿉니다. Interface 1(채널 B)은 그대로 둡니다.

쓴 시리얼은 `software/eeprom/serials.csv`에 한 줄 적어 두면 제작 이력이 남습니다.
