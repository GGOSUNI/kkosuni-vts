# -*- coding: utf-8 -*-
"""새 화면의 단추를 실제로 눌러 보는 시험. 보이지 않는 데스크톱에서 돌린다(화면점검.py 와 같은 방법).
실제 설정은 읽지도 고치지도 않고, AI 는 가짜 대답, 소리는 안 냄, 마이크·VTube Studio·치지직은 안 붙음."""
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vt  # noqa: E402

vt.CONFIG_PATH = HERE / "점검용_config_누르기.json"
vt.setup_logging()
app = vt.KkosuniApp()
app.geometry("1440x820+0+0")
errors, spoken, started = [], [], []
app.report_callback_exception = lambda *a: errors.append(repr(a[1]))
app.vts._kick.set()
app.vts.connect_now = lambda *a, **k: started.append("vts")
app.vts.wanted = lambda: False
app.voice.synthesize = lambda text, cfg: (spoken.append(text), (vt.np.zeros(0, "float32"), 24000))[1]
app.chzzk.start = lambda: started.append("chat")


class FakeClient:
    """'반가워 …' 를 조금씩 흘려 주는 가짜 AI."""
    class chat:
        class completions:
            @staticmethod
            def create(messages, **_k):
                started.append(messages[-1]["content"])
                for w in ("(시청자 '가' 님 채팅) ", "반가워 ", "친구야! ", "오늘도 재밌게 놀자."):
                    time.sleep(0.05)
                    yield types.SimpleNamespace(choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content=w))])


app.client_for = lambda provider: FakeClient


def run(sec=0.7):
    end = time.time() + sec
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def walk(w):
    yield w
    for x in w.winfo_children():
        yield from walk(x)


def buttons(text):
    return [w for w in walk(app) if isinstance(w, vt.ctk.CTkButton) and w.cget("text") == text and w.winfo_viewable()]


def press(text, n=0):
    found = buttons(text)
    assert found, f"단추가 안 보임: {text}"
    found[n].invoke()
    run(0.15)


run(0.3)
# 1) 화면·탭 넘기기 — 탭마다 오류 없이 뜨나
press("설정")
for name in app.TABS:
    press(name)
    assert app._pages[name].winfo_ismapped(), name
print("탭 여덟 개 넘기기 OK")

# 2) 고르는 단추 → 설정이 바뀌고 고른 것만 분홍 테두리
press("대화")
press("내 PC")
assert app.cfg["llm_provider"] == "local" and app.local_box.winfo_ismapped()
press("Gemini")
assert app.cfg["llm_provider"] == "gemini" and not app.local_box.winfo_ismapped()
assert buttons("Gemini")[0].cget("border_color") == vt.C_PINK != buttons("내 PC")[0].cget("border_color")
press("목소리")
for text, eng in (("카사네 테토 · 무료", "teto"), ("Edge · 온라인, 무료", "edge"), ("OpenAI · 유료", "openai"),
                  ("Google · 유료", "google"), ("Supertonic · 내장, 무료", "supertonic")):
    press(text)
    assert app.cfg["tts_engine"] == eng and app.tts_frames[eng].winfo_ismapped()
press("장치")
press("가상 케이블")
assert app.cfg["lipsync"] == "cable" and app._dev_box["out_main"].winfo_ismapped()
press("VTube Studio에 바로")
assert app.cfg["lipsync"] == "vts" and not app._dev_box["out_main"].winfo_ismapped()
print("고르는 단추 OK")

# 3) 두 화면에 같이 있는 '알아서 대꾸'·소리 크기가 같이 움직이나
sw = {}
for page, root in (("방송", app.live), ("설정", app._pages["채팅"])):
    sw[page] = [w for w in walk(root) if isinstance(w, vt.ctk.CTkSwitch) and w.cget("variable") is app._vars["chat_auto"]][0]
was = app.cfg["chat_auto"]
sw["방송"].toggle()
assert app.cfg["chat_auto"] is (not was) and sw["설정"].get() == (not was)
sw["설정"].toggle()
assert app.cfg["chat_auto"] is was and sw["방송"].get() == was
print("두 화면 같은 스위치 OK")

# 4) 기억 지우기는 한 번 더 물음
app.history = [{"role": "user", "content": "가"}, {"role": "assistant", "content": "나"}]
press("대화")
run()
assert "1번" in app.mem_lab.cget("text")
press("기억 지우기…")
press("취소")
assert len(app.history) == 2 and buttons("기억 지우기…") and not buttons("지우기")
press("기억 지우기…")
press("지우기")
assert not app.history and buttons("기억 지우기…") and not buttons("지우기")
print("기억 지우기 OK")

# 5) 채팅 끊김 알림: 다시 연결 · 닫기 · 풀렸다 또 끊기면 다시 알림
app.whisper.state = app.voice.super_state = "ready"
app.keys.update(Google="x", OpenAI="x")
app.cfg.update(chat_on=True, chzzk_channel="0123456789abcdef" * 2, chat_gap_sec=60)
app.running = True
c = app.chzzk
c._set(c.gen, "bad", "치지직에서 입장을 거절했어요")
press("방송")
run()
assert app.warn.winfo_ismapped() and "끊겼" in app.warn_t.cget("text"), app.warn_t.cget("text")
press("지금 다시 연결")
assert started == ["chat"], started
press("닫기")
run()
assert not app.warn.winfo_ismapped()
c._set(c.gen, "on")
run()
c._set(c.gen, "bad", "치지직에서 입장을 거절했어요")
run()
assert app.warn.winfo_ismapped(), "다시 끊겼는데 안 알림"
c._set(c.gen, "on")
c.live_open = True
run()
print("끊김 알림 OK")

# 6) [대꾸] → 그 채팅에 대답하고, 머리말은 안 읽고, 지난 대화에 남나
c.last_pick = time.time() - 5
c.feed("가나다", "오늘 뭐 먹었어요?")
c.feed("라마바", "이번 판 이길까요?")
run()
assert len(buttons("대꾸")) == 2
press("대꾸", 1)  # 아래쪽 = 먼저 온 채팅
run(1.2)
assert "가나다" in started[-1] and "오늘 뭐 먹었어요?" in started[-1], started
assert spoken and not any("시청자" in s for s in spoken), spoken
assert app.turns[-1]["who"] == "가나다" and app.turns[-1]["say"] == "반가워 친구야! 오늘도 재밌게 놀자.", app.turns[-1]
assert len(buttons("대꾸")) == 1 and app.say_lab.cget("text").startswith("반가워")
assert app.ai_ok and not app.ai_why
print("대꾸 단추 OK — 읽은 말:", spoken)

# 7) 가짜 채팅으로 시험(설정 → 채팅)
press("설정")
press("채팅")
nick, msg = [w for w in walk(app._pages["채팅"]) if isinstance(w, vt.ctk.CTkEntry) and w.cget("placeholder_text")]
msg.insert(0, "꼬순아 노래 한 곡만")
c.last_pick = time.time() - 5
press("보내기")
run(1.2)
assert "노래 한 곡만" in started[-1] and msg.get() == ""
print("가짜 채팅 OK")

app.running = False
app.destroy()
vt.CONFIG_PATH.unlink(missing_ok=True)
assert not errors, errors
print("통과")
