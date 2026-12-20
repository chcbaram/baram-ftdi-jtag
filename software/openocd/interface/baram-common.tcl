# BARAM-FTDI-JTAG 공통: FT2232HL 채널 A(MPSSE), 보드 선택
#
# 환경변수
#   BARAM_SERIAL=BJ261220093045  여러 보드 중 하나를 시리얼로 지정
#   BARAM_ANY=1                  EEPROM을 아직 쓰지 않은 보드(제품명 없음)도 연다

adapter driver ftdi
ftdi vid_pid 0x0403 0x6010
ftdi channel 0

if {![info exists ::env(BARAM_ANY)] || $::env(BARAM_ANY) eq "" || $::env(BARAM_ANY) eq "0"} {
	ftdi device_desc "BARAM-FTDI-JTAG"
}
if {[info exists ::env(BARAM_SERIAL)] && $::env(BARAM_SERIAL) ne ""} {
	adapter serial $::env(BARAM_SERIAL)
}
