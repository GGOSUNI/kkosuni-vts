# -*- coding: utf-8 -*-
"""[대화] 탭 '목록 불러오기' 실패가 화면에 보이는지 확인. 화면 밖에 점검용 창을 띄우고, 실제 설정은 안 건드림."""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vt  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
vt.CONFIG_PATH = HERE / "점검용_config_모델.json"  # 실제 설정과 분리
with vt.screen_grabber() as s:
    right_edge = max(m["left"] + m["width"] for m in s.monitors[1:])
vt.setup_logging()
vt.ctk.set_appearance_mode("dark")
app = vt.KkosuniApp()
app.title("꼬순이점검")
app.geometry(f"+{right_edge + 200}+0")  # 모든 모니터 오른쪽 바깥
app.cfg["llm_provider"] = "openai"


def boom(provider):
    time.sleep(0.5)
    raise vt.MissingKey("OpenAI API 키가 없어요.")


app.client_for = boom  # 열쇠가 없는 상황을 흉내


def texts():
    return [w.cget("text") for w in app.model_list.winfo_children()]


app.fetch_models()
first = texts()  # 일꾼이 끝나기 전, 누른 바로 그 자리
app.fetch_models()  # 연달아 눌러도 한 번만
for _ in range(20):
    app.update()
    time.sleep(0.1)
last = texts()
print("누른 직후:", first)
print("실패 뒤:", last)
assert first == ["불러오는 중…"], first
assert len(last) == 1 and last[0].startswith("못 불러왔어요"), last
app._show_models("openai", ["gpt-x", "gpt-y"])
assert texts() == ["gpt-x", "gpt-y"]
app._show_models("openai", [])
assert texts() == ["쓸 수 있는 모델이 없어요."]
app.destroy()
print("통과")
