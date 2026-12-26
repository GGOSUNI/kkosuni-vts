# -*- coding: utf-8 -*-
"""채팅 고르는 차례·끊김 표시 시험(인터넷·AI·창 안 씀, 1초)."""
import queue
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import vt  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


class FakeApp:
    def __init__(self, **cfg):
        self.cfg = dict(vt.DEFAULTS, chat_on=True, wake="꼬순", aliases="", chat_gap_sec=20, **cfg)
        self.running, self.busy, self.brain_q = True, False, queue.Queue()

    def is_busy(self):
        return self.busy


def fresh(**cfg):
    app = FakeApp(**cfg)
    return app, vt.ChzzkChat(app)


def picked(app):
    out = []
    while not app.brain_q.empty():
        out.append(app.brain_q.get()[4].msg)
    return out


# 1) 차례: 후원 → 꼬순이를 부른 것 → 아무거나, 간격 전엔 안 고름, 말하는 중엔 기다림
app, c = fresh()
c.feed("가", "안녕하세요")
c.feed("나", "꼬순아 노래해")
pay = c.feed("다", "응원해요", 1000)
assert c.next_up() is pay
app.busy = True
c._maybe_pick()
assert picked(app) == [], "말하는 중에 골랐음"
app.busy = False
c._maybe_pick()
assert picked(app) == ["응원해요"] and pay.done
call = c.feed("라", "꼬순이 뭐 해")
c.feed("마", "ㅋㅋㅋ 웃겨")
c._maybe_pick()
assert picked(app) == [], "간격 전에 골랐음"
c.last_pick = time.time() - 21
assert c.next_up() is call
c._maybe_pick()
assert picked(app) == ["꼬순이 뭐 해"]

# 2) [대꾸]: 간격을 안 기다리고, 말하는 중이면 끝난 뒤 누른 차례대로, 같은 채팅에 두 번 안 함
app, c = fresh()
c.last_pick = time.time() - 2
a, b = c.feed("가", "하나"), c.feed("나", "둘")
app.busy = True
c.ask(b)
c.ask(a)
c.ask(b)
assert picked(app) == [] and c.next_up() is b
app.busy = False
c._maybe_pick()
c.last_pick -= 2
c._maybe_pick()
assert picked(app) == ["둘", "하나"]
c.last_pick -= 60
c.ask(a)
c._maybe_pick()
assert picked(app) == [], "대꾸한 채팅에 또 대꾸함"
d = c.feed("다", "셋")
c.asked.append(d)
d.done = True  # 누르는 사이에 저절로 골라진 채팅
c._maybe_pick()
assert picked(app) == [], "저절로 고른 채팅에 또 대꾸함"

# 3) '알아서 대꾸' 를 끄면 누른 것만
app, c = fresh(chat_auto=False)
x = c.feed("가", "꼬순아 안녕", 5000)
c._maybe_pick()
assert picked(app) == [] and c.next_up() is None
c.ask(x)
assert picked(app) == ["꼬순아 안녕"]

# 4) 1분 지난 채팅엔 알아서 대꾸 안 함, 막을 말은 목록에도 안 들어감
app, c = fresh()
c.feed("가", "옛날 채팅").t -= 70
c._maybe_pick()
assert picked(app) == []
assert c.feed("나", "시 발") is None and len(c.recent) == 1

# 5) 끊김 표시: 다시 붙어 보는 동안 처음 끊긴 때를 지키고, 옛 연결은 새 상태를 못 덮음
app, c = fresh()
c.gen = 1
c._set(1, "bad", "가")
t0 = c.bad_since
c._set(1, "bad", "나")
assert (c.bad_since, c.why) == (t0, "나")
c.gen = 2
c._set(2, "on")
c._set(1, "bad", "옛 연결")
assert c.state == "on"

# 6) 머리말 떼기(받는 중이라 안 닫힌 것도)
assert vt.drop_head("(시청자 '가' 님 채팅) 반가워") == "반가워"
assert vt.drop_head("(시청자 '가") == ""
assert vt.drop_head("(웃음) 반가워") == "(웃음) 반가워"
print("통과")
