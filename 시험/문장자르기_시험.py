"""문장 자르기(sentence_cut) 규칙 확인 + 지난 방송 대답으로 문장 사이 빈 시간 어림.
python 시험\\문장자르기_시험.py   (앱·소리 장치 안 씀, 기록 파일만 읽음)"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import vt  # noqa: E402

cut = vt.sentence_cut
# 문장 끝
assert cut("응. 그래") == 2
assert cut("아직 안 끝난 말") == -1
# 짧은 말줄임은 문장 끝이 아님, 긴 말 뒤 말줄임은 문장 끝
assert cut("음... 그게 말이야. 다음") == len("음... 그게 말이야.")
assert cut("아~ 맞다! 그") == len("아~ 맞다!")
assert cut("그건 좀 생각해 봐야겠는데... 음") == len("그건 좀 생각해 봐야겠는데...")
# 쉼표: 급하지 않으면(0) 안 뗌, 급하면 18자 넘게 모였을 때만
LONG = "고민할 시간에 예능감이나 좀 챙기지, 맨날 게임 하면서 한숨만 푹푹 쉬면 누가 보고 싶겠어? 다음"
assert cut(LONG) == LONG.index("?") + 1
assert cut(LONG, 18) == LONG.index(",") + 1
assert cut("아니, 그게 아니라 내가 하려던 말은 그게 아니고", 18) == -1  # 짧은 머리 '아니,'
assert cut("포탄이 1,000발이나 남았는데 왜 안 쏘고 있어? 다", 18) == len("포탄이 1,000발이나 남았는데 왜 안 쏘고 있어?")  # 숫자 쉼표
assert cut("오늘은 미니맵 좀 보면서 하자고 했는데, 맞지? 다", 18) == len("오늘은 미니맵 좀 보면서 하자고 했는데, 맞지?")  # 꼬리가 짧으면 통째로
assert cut("Well, I think, you know, ok", 40) == -1
print("규칙 확인 통과")


# ── 지난 방송 대답으로 어림: 오늘 잰 만들기 속도(스레드 8개)에서 쉼표 떼기 전·후
def old_cut(buf):
    m = vt._SENT_END.search(buf)
    return m.end() if m and m.end() >= 2 else -1


def pieces(text, new):
    out, buf = [], text
    while True:
        c = cut(buf, 18 if len(out) <= 1 else 0) if new else old_cut(buf)  # 글이 한꺼번에 온다고 보면 앞 두 조각만 급함
        if c <= 0:
            break
        out.append(buf[:c])
        buf = buf[c:]
    if buf.strip():
        out.append(buf)
    return [p.strip() for p in out if vt.clean_for_tts(p)]


def gaps(ps):
    """(첫 소리까지, 조각 사이 빈 시간들). 길이 = 0.45+0.107×글자, 만들기 = 0.63+0.54×길이 (12-22 잰 값에 맞춘 식)"""
    done = play_end = 0.0
    first, out = None, []
    for p in ps:
        d = 0.45 + 0.107 * len(p)
        done += 0.63 + 0.54 * d
        if first is None:
            first = done
        else:
            out.append(max(0.0, done - play_end))
        play_end = max(done, play_end) + d
    return first, out


answers = []
for name in ("vt.log.1", "vt.log"):
    path = os.path.join(ROOT, "logs", name)
    if os.path.exists(path):
        for line in open(path, encoding="utf-8", errors="replace"):
            m = re.search(r"대화: 💖 꼬순이(?:\(화면\))?: (.+)", line)
            if m and line[:10] >= "2026-12-14":
                answers.append(re.sub(r"^\(시청자[^()]*\)\s*", "", m.group(1).strip()))
for label, new in (("전", False), ("후", True)):
    firsts, gs = [], []
    for a in answers:
        f, g = gaps(pieces(a, new))
        if f is not None:
            firsts.append(f)
            gs += g
    print(f"쉼표 떼기 {label}: 대답 {len(firsts)}개 · 첫 소리까지 평균 {sum(firsts) / max(len(firsts), 1):.2f}초 · "
          f"문장 사이 {len(gs)}곳 중 1초 넘게 빈 곳 {sum(g > 1 for g in gs)} · 0.3초 넘게 {sum(g > 0.3 for g in gs)} · "
          f"가장 긴 빈 시간 {max(gs, default=0):.1f}초")
