"""BARAM-FTDI-JTAG 커넥터 핀맵 SVG 생성기.

    python3 docs/images/gen_pinout.py      # docs/images/pinout.svg 갱신

핀 배치는 hardware/의 회로도 기준이다. 핀을 고치면 README의 핀맵 표도 함께 고친다.
"""
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "pinout.svg")
W, H = 1280, 960
FONT = "Helvetica, Arial, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"

C = {
    "pwr": ("#d64545", "#fff"),
    "gnd": ("#3b3b3b", "#fff"),
    "jtag": ("#2f6fd6", "#fff"),
    "uart": ("#2e9e5b", "#fff"),
    "esp": ("#e08a1e", "#fff"),
}

parts = []
add = parts.append


def tw(s, size):
    """대략적인 글자 폭 (한글은 넓게)."""
    return sum(size * (1.0 if ord(ch) > 0x1100 else 0.56) for ch in s)


def text(x, y, s, size=14, weight="normal", anchor="start", fill="#222", rotate=None):
    tr = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
    add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}" fill="{fill}"{tr}>{s}</text>')


def tag(x, y, num, label, kind, w=176, h=22, sub=None):
    bg, fg = C[kind]
    add(f'<rect x="{x}" y="{y - h / 2}" width="{w}" height="{h}" rx="5" fill="{bg}"/>')
    add(f'<rect x="{x + 3}" y="{y - h / 2 + 3}" width="24" height="{h - 6}" rx="3" fill="#fff"/>')
    text(x + 15, y + 5, num, 12, "bold", "middle", bg)
    text(x + 34, y + 5, label, 14, "bold", "start", fg)
    if sub:
        text(x + w - 8, y + 5, sub, 11, "normal", "end", fg)


def vtag(x, y_bottom, num, label, kind, h=104, w=20):
    bg, fg = C[kind]
    add(f'<rect x="{x - w / 2}" y="{y_bottom - h}" width="{w}" height="{h}" rx="5" fill="{bg}"/>')
    add(f'<rect x="{x - w / 2 + 3}" y="{y_bottom - 24}" width="{w - 6}" height="21" rx="3" fill="#fff"/>')
    text(x, y_bottom - 9, num, 12, "bold", "middle", bg)
    text(x + 4.5, y_bottom - 30, label, 12, "bold", "start", fg, rotate=-90)


def line(x1, y1, x2, y2):
    add(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#9a9a9a" stroke-width="1.3" fill="none"/>')


def pin(x, y, r=5):
    add(f'<rect x="{x - r}" y="{y - r}" width="{2 * r}" height="{2 * r}" fill="#d9b54a" stroke="#7a5d10"/>')


def pin1_mark(x, y):
    add(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#fff" stroke="#3d1b5c"/>')


add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
    f'aria-labelledby="t"><title id="t">BARAM-FTDI-JTAG R1.0 커넥터 핀맵</title>')
add(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

text(40, 50, "BARAM-FTDI-JTAG R1.0 — Connector Pinout", 26, "bold")
text(40, 78, "보드 윗면 기준 · T_TX/T_RX는 타깃 기준 표기 (타깃의 TX를 T_TX에, RX를 T_RX에 그대로 연결)", 15, "normal", fill="#555")

BX, BY, BW, BH = 400, 300, 520, 500

# 보드
add(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="18" fill="#5b2a86" stroke="#3d1b5c" stroke-width="2"/>')
for cx, cy in ((BX + 26, BY + 26), (BX + BW - 26, BY + 26), (BX + 26, BY + BH - 26), (BX + BW - 60, BY + BH - 26)):
    add(f'<circle cx="{cx}" cy="{cy}" r="11" fill="#c98a5a" stroke="#fff" stroke-width="2"/>')
add(f'<rect x="{BX + 190}" y="{BY + 190}" width="120" height="120" rx="6" fill="#1d1d1d"/>')
text(BX + 250, BY + 246, "FT2232HL", 15, "bold", "middle", "#ddd")
text(BX + 250, BY + 266, "U1", 12, "normal", "middle", "#aaa")
text(BX + 250, BY + 370, "BARAM-FTDI-JTAG", 20, "bold", "middle", "#fff")
text(BX + 30, BY + BH - 50, "R1.0", 14, "bold", "start", "#fff")

# LED / 버튼 (왼쪽 위)
add(f'<rect x="{BX + 48}" y="{BY + 54}" width="20" height="10" fill="#ff6b6b"/>')
add(f'<rect x="{BX + 76}" y="{BY + 54}" width="20" height="10" fill="#f2f2f2"/>')
text(BX + 58, BY + 84, "ACT", 12, "bold", "middle", "#fff")
text(BX + 86, BY + 84, "USR", 12, "bold", "middle", "#fff")
for i, name in enumerate(("EN", "BOOT")):
    x = BX + 104 + i * 32
    add(f'<rect x="{x}" y="{BY + 44}" width="28" height="28" rx="5" fill="#d8cfc0" stroke="#999"/>')
    add(f'<circle cx="{x + 14}" cy="{BY + 58}" r="8" fill="#bfb4a2"/>')
    text(x + 14, BY + 90, name, 12, "bold", "middle", "#fff")
add(f'<rect x="{BX + 50}" y="{BY + 140}" width="20" height="10" fill="#7fe07f"/>')
text(BX + 78, BY + 150, "PWR", 12, "bold", "start", "#fff")

# USB-C (왼쪽)
add(f'<rect x="{BX - 24}" y="{BY + 250}" width="54" height="74" rx="10" fill="#c0c0c0" stroke="#777"/>')
text(BX - 40, BY + 282, "USB-C", 17, "bold", "end")
text(BX - 40, BY + 302, "5V · USB 2.0 High-Speed", 13, "normal", "end", "#555")

# 왼쪽 설명: LED · 버튼
lx, ly = 40, BY - 10
text(lx, ly, "LED · 버튼", 17, "bold")
rows = [("ACT", "빨강 LED", "OpenOCD 통신 중 깜빡임"),
        ("USR", "흰색 LED", "사용자 LED (ftdi set_signal LED2 1)"),
        ("PWR", "초록 LED", "디버거 3.3V 전원"),
        ("EN", "버튼", "ESP32 리셋"),
        ("BOOT", "버튼", "ESP32 다운로드 모드 (IO0)")]
for i, (a, b, c) in enumerate(rows):
    y = ly + 30 + i * 40
    text(lx, y, a, 14, "bold")
    text(lx + 48, y, b, 13, "normal", fill="#666")
    text(lx, y + 18, c, 13, "normal", fill="#444")

# H5: ESP32 7핀 헤더 (위쪽), 1번 = 5V 왼쪽
h5 = [("1", "5V", "pwr"), ("2", "3V3", "pwr"), ("3", "GND", "gnd"), ("4", "T_TX", "uart"),
      ("5", "T_RX", "uart"), ("6", "EN", "esp"), ("7", "BOOT", "esp")]
hx0, hy, hs = BX + 178, BY + 16, 23
for i, (n, s, k) in enumerate(h5):
    x = hx0 + i * hs
    pin(x, hy)
    line(x, hy - 6, x, BY - 20)
    vtag(x, BY - 20, n, s, k)
pin1_mark(hx0, hy + 15)
hc = hx0 + 3 * hs
text(hc, BY - 160, "H5 · ESP32 헤더", 15, "bold", "middle")
text(hc, BY - 142, "2.54mm 1×7", 12, "normal", "middle", "#666")

# CN2: ESP32 6핀, 실크 B E R T G 5V, 1번 = 5V 오른쪽
cn2 = [("6", "BOOT", "esp"), ("5", "EN", "esp"), ("4", "T_RX", "uart"), ("3", "T_TX", "uart"),
       ("2", "GND", "gnd"), ("1", "5V", "pwr")]
cx0, cy, cs = BX + 356, BY + 16, 23
for i, (n, s, k) in enumerate(cn2):
    x = cx0 + i * cs
    pin(x, cy)
    line(x, cy - 6, x, BY - 20)
    vtag(x, BY - 20, n, s, k)
pin1_mark(cx0 + 5 * cs, cy + 15)
cc = cx0 + 2.5 * cs
text(cc, BY - 160, "CN2 · ESP32", 15, "bold", "middle")
text(cc, BY - 142, "1.25mm 6핀 (실크 B E R T G 5V)", 12, "normal", "middle", "#666")

# 오른쪽: SWD CN3, JTAG CN1 (위→아래 큰 번호부터)
tx = BX + BW + 70
swd = [("6", "T_TX", "uart", ""), ("5", "T_RX", "uart", ""), ("4", "GND", "gnd", ""),
       ("3", "SWCLK", "jtag", "= TCK"), ("2", "SWDIO", "jtag", "= TDO *"), ("1", "3V3", "pwr", "SW1 경유")]
sx, sy0, ss = BX + BW - 16, BY + 80, 26
text(tx, sy0 - 28, "CN3 · SWD", 15, "bold")
text(tx + 88, sy0 - 28, "1.25mm 6핀", 12, "normal", fill="#666")
for i, (n, s, k, sub) in enumerate(swd):
    y = sy0 + i * ss
    pin(sx, y)
    line(sx + 6, y, tx, y)
    tag(tx, y, n, s, k, sub=sub)
pin1_mark(sx - 15, sy0 + 5 * ss)

jtag = [("10", "GND", "gnd", ""), ("9", "GND", "gnd", ""), ("8", "T_TX", "uart", ""), ("7", "T_RX", "uart", ""),
        ("6", "TRST", "jtag", ""), ("5", "TMS", "jtag", ""), ("4", "TCK", "jtag", ""),
        ("3", "TDI", "jtag", ""), ("2", "TDO", "jtag", ""), ("1", "3V3", "pwr", "SW1 경유")]
jx, jy0, js = BX + BW - 16, BY + 282, 23
text(tx, jy0 - 28, "CN1 · JTAG", 15, "bold")
text(tx + 96, jy0 - 28, "1.25mm 10핀", 12, "normal", fill="#666")
for i, (n, s, k, sub) in enumerate(jtag):
    y = jy0 + i * js
    pin(jx, y)
    line(jx + 6, y, tx, y)
    tag(tx, y, n, s, k, sub=sub)
pin1_mark(jx - 15, jy0 + 9 * js)

# 3V3_O 스위치 (아래)
sw_x, sw_y = BX + 210, BY + BH - 60
add(f'<rect x="{sw_x}" y="{sw_y}" width="80" height="26" rx="4" fill="#e8e8e8" stroke="#999"/>')
add(f'<rect x="{sw_x + 45}" y="{sw_y + 4}" width="30" height="18" rx="3" fill="#555"/>')
text(sw_x - 10, sw_y + 18, "OFF", 12, "bold", "end", "#fff")
text(sw_x + 90, sw_y + 18, "ON", 12, "bold", "start", "#fff")
text(sw_x + 40, sw_y - 10, "3V3_O (SW1)", 12, "bold", "middle", "#fff")
text(BX + BW / 2, BY + BH + 32, "SW1 ON = 커넥터 3V3 핀으로 타깃에 3.3V 공급 · 타깃이 자체 전원이면 OFF", 14, "normal", "middle", "#333")

# 범례
ly = H - 64
items = [("pwr", "전원  3V3 = 타깃용 3.3V(SW1) · 5V = USB VBUS"), ("gnd", "GND"),
         ("jtag", "JTAG / SWD"), ("uart", "UART (채널 B, 모든 커넥터 공통)"), ("esp", "ESP32 제어")]
x = 40
for k, label in items:
    add(f'<rect x="{x}" y="{ly - 13}" width="16" height="16" rx="3" fill="{C[k][0]}"/>')
    text(x + 22, ly, label, 13)
    x += 22 + tw(label, 13) + 26
pin1_mark(48, ly + 28)
text(60, ly + 33, "1번 핀      * CN3 2번(SWDIO)은 R1.0 실크에 표기가 없음. 회로도 기준 SWDIO = TDO 넷 · R1.1은 CN3 5번 = T_TX, 6번 = T_RX", 13, "normal", fill="#333")

add("</svg>")
open(OUT, "w", encoding="utf-8").write("\n".join(parts))
print("ok", OUT)
