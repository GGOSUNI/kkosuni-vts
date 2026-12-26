# -*- coding: utf-8 -*-
"""꼬순이 VTS 화면 점검: 점검용 창에 보기 글을 채워 화면마다 찍는다(시험\\화면\\*.png).
보이지 않는 데스크톱에서 돌린다(사용자 화면에 창을 띄우지 않음):
  python C:\\Users\\tomca\\Downloads\\smartdaddy-video-edit\\_run\\hidden_run.py --timeout 110 python 시험\\화면점검.py [작게]
실제 설정(kkosuni_config.json)은 읽기만 하고, 마이크·채팅·AI·VTube Studio 는 켜지 않는다. '작게' = 가장 작은 창 크기로."""
import ctypes
import ctypes.wintypes as wt
import json
import sys
import threading
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vt  # noqa: E402

real = vt.CONFIG_PATH
SMALL = "작게" in sys.argv
vt.CONFIG_PATH = HERE / ("점검용_config_작게.json" if SMALL else "점검용_config.json")  # 실제 설정과 분리
if real.exists():
    cfg = json.loads(real.read_text("utf-8"))
    cfg["chzzk_channel"] = "https://chzzk.naver.com/" + "0123456789abcdef" * 2
    vt.CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False), "utf-8")
OUT = HERE / ("화면_작게" if SMALL else "화면")
OUT.mkdir(exist_ok=True)
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32


class BIH(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                ("biClrImportant", wt.DWORD)]


def capture(hwnd, path):
    r = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    w, h = r.right, r.bottom
    hdc = user32.GetDC(hwnd)
    mem = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mem, bmp)
    user32.PrintWindow(hwnd, mem, 3)  # 창 안쪽만
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(BIH(40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(hwnd, hdc)
    Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).save(path)


# '말하는 중' 그림용 — 재생 스레드가 바로 꺼 버려서 읽을 때만 켜진 것처럼
TALK = [False]
vt.Player.playing = property(lambda p: TALK[0] or p.__dict__.get("_playing", False), lambda p, v: p.__dict__.update(_playing=v))
vt.Player.level = property(lambda p: 0.09 if TALK[0] else p.__dict__.get("_level", 0.0), lambda p, v: p.__dict__.update(_level=v))

vt.setup_logging()
vt.ctk.set_appearance_mode("dark")
app = vt.KkosuniApp()
app.title("꼬순이점검")
app.geometry("1260x720+0+0" if SMALL else "1440x820+0+0")
app.update()
hwnd = int(app.wm_frame(), 16)
errors = []
app.report_callback_exception = lambda *a: errors.append(a[1])


def shot(name, wait=0.9, talking=False):
    end = time.time() + wait
    while time.time() < end:
        TALK[0] = talking
        app.update()
        time.sleep(0.03)
    capture(hwnd, OUT / f"{name}.png")
    print(name)


def turn(ago, heard, say, who="나", pay=0, look=False):
    app.turns.append({"t": time.time() - ago, "who": who, "me": who == "나", "pay": pay, "heard": heard, "say": say,
                      "look": look, "fail": ""})


# 켜기 전
shot("1_켜기전")

# 방송 중 — 진짜로 켜지 않고 켜진 것처럼 값만 채움
app._save_job = None
app.cfg.update(chat_on=True, chat_auto=True, chat_gap_sec=25, llm_provider="gemini", lipsync="vts", tts_engine="supertonic")
app.keys.update(Google="x", OpenAI="x")
app.running = True
app.chzzk._maybe_pick = lambda: None  # 보기 채팅에 진짜로 대답하지 않게
app.vts._loop = app.vts.wanted = lambda: False
app.whisper.state, app.voice.super_state, app.ai_ok = "ready", "ready", True
app.stats["llm_calls"] = 38


class FakeVTS:
    state, line, yielding, model = "on", "연결됨 ✓ · 모델 꼬순이", False, "꼬순이"
    connect_now = test = shutdown = lambda *a, **k: None
    _kick = threading.Event()

    @staticmethod
    def wanted():
        return True


app.vts.shutdown()
app.vts = FakeVTS()
turn(700, "꼬순아 안녕", "왔어? 오늘은 좀 늦었네~")
turn(410, "꼬순이 노래도 해요?", "감자도리야, 노래는 음치라 비밀이야. 대신 응원은 잘해!", "감자도리")
turn(250, "화면 봐, 이거 이길 수 있을까?", "음… 체력 바가 반도 안 남았는데? 일단 뒤로 빠져!", look=True)
turn(70, "방송 재밌어요 화이팅!", "밤토리야 고마워! 덕분에 오늘 저녁은 치킨이다.", "밤토리", 5000)
turn(6, "꼬순아 방금 거 봤어?", "봤지! 근데 그걸 거기서 놓치냐, 손가락에 버터 발랐어?")
c = app.chzzk
c.state, c.on_at, c.last_pick, c.live_open = "on", time.time() - 600, time.time() - 13, True
c.last_at = time.time()
c.feed("밤하늘", "오늘 몇 시까지 하세요?")
c.feed("도토리", "방금 진짜 아까웠다 ㅋㅋㅋ")
c.feed("초코우유", "꼬순이 오늘 왜 이렇게 기분 좋아 보여요? 뭐 좋은 일 있었나요 궁금해요")
c.feed("감자튀김", "꼬순아 응원 한마디만 해 주라", 1000)
c.recent[0].done = True
shot("2_방송중", talking=True)

c._set(c.gen, "bad", "치지직에서 입장을 거절했어요")
c.bad_since = time.time() - 250
app.player.playing = False
app.recorder.in_speech = True
app.heard = (time.time(), "아 여기서 왼쪽으로 돌았어야 했네")
shot("3_채팅끊김")
app.recorder.in_speech = False
app.running = False

for i, name in enumerate(app.TABS, 4):
    app.show_tab(name)
    shot(f"{i}_설정_{name.replace(' ', '')}")


def press(text):
    todo = [app]
    while todo:
        w = todo.pop()
        if isinstance(w, vt.ctk.CTkButton) and w.cget("text") == text and w.winfo_viewable():
            return w.invoke()
        todo += w.winfo_children()
    raise SystemExit("단추가 안 보임: " + text)


app.show_tab("대화")
app.update()
press("내 PC")
app.show_tab("대화")
shot("12_설정_대화_내PC")
app.show_tab("장치")
app.update()
press("가상 케이블")
shot("13_설정_장치_케이블")
app.destroy()
vt.CONFIG_PATH.unlink(missing_ok=True)
print("화면 오류:", errors or "없음")
