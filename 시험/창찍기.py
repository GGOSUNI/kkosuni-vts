# -*- coding: utf-8 -*-
"""꼬순이 VTS 창 내용만 찍어서 시험 폴더에 저장.
창을 앞으로 끌어오지 않고(PrintWindow) 다른 창·게임에 가려져 있어도 꼬순이 창만 찍는다."""
import ctypes
import ctypes.wintypes as wt
import sys
from pathlib import Path

from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
user32.SetProcessDPIAware()
found = []


@ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
def enum(hwnd, _):
    n = user32.GetWindowTextLengthW(hwnd)
    if n and user32.IsWindowVisible(hwnd):
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if buf.value.startswith("꼬순이 VTS"):
            found.append(hwnd)
    return True


user32.EnumWindows(enum, 0)
if not found:
    print("꼬순이 VTS 창을 못 찾음")
    sys.exit(1)
hwnd = found[0]
if user32.IsIconic(hwnd):
    print("창이 최소화돼 있어서 못 찍음")
    sys.exit(1)

r = wt.RECT()
user32.GetWindowRect(hwnd, ctypes.byref(r))
w, h = r.right - r.left, r.bottom - r.top
hdc = user32.GetWindowDC(hwnd)
mem = gdi32.CreateCompatibleDC(hdc)
bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
gdi32.SelectObject(mem, bmp)
user32.PrintWindow(hwnd, mem, 2)  # PW_RENDERFULLCONTENT


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                ("biClrImportant", wt.DWORD)]


bmi = BITMAPINFOHEADER(40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
buf = ctypes.create_string_buffer(w * h * 4)
gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bmi), 0)
gdi32.DeleteObject(bmp)
gdi32.DeleteDC(mem)
user32.ReleaseDC(hwnd, hdc)
img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1)
out = Path(__file__).resolve().parent / (sys.argv[1] if len(sys.argv) > 1 else "창.png")
img.save(out)
print(out, img.size)
