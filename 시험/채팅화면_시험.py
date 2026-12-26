"""게임 묻는 채팅 → 화면 보고 대답 시험. 사용자 화면은 안 찍고 월탱 녹화 한 장면으로 대신(GPU 안 씀)."""
import base64
import json
import queue
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import vt  # noqa: E402


class FakeApp:
    def __init__(self, cfg):
        self.cfg, self.running, self.brain_busy, self.brain_q = cfg, True, False, queue.Queue()

    def is_busy(self):
        return False


cfg = dict(vt.DEFAULTS, chat_on=True, chat_gap_sec=0)
app = FakeApp(cfg)
chat = vt.ChzzkChat(app)
for msg, want in [("이거 무슨 게임이에요?", "vision"), ("지금 뭐 해요", "vision"), ("꼬순아 밥 먹었어?", "chat"), ("화면 봐", "vision")]:
    chat.feed("시청자", msg)
    chat.last_pick = 0
    chat._maybe_pick()
    kind = app.brain_q.get_nowait()[0]
    print(("OK " if kind == want else "X  ") + f"{msg} → {kind}")

src = r"C:\영상공장\시험\월탱POTG_1130\미리보기\2_고갯길_2연속격파_최고판.mp4"
jpg = subprocess.run(["ffmpeg", "-v", "error", "-ss", "8", "-i", src, "-frames:v", "1", "-vf", "scale=1280:-2",
                      "-f", "image2", "-c:v", "mjpeg", "-"], capture_output=True, check=True).stdout
b64 = base64.b64encode(jpg).decode()
cfg2 = dict(vt.DEFAULTS, **json.loads((Path(vt.__file__).parent / "kkosuni_config.json").read_text("utf-8")), chat_on=True)
cli = vt.OpenAI(api_key=vt.keyring.get_password(vt.KEYRING_SERVICE, "Google"), base_url=vt.GEMINI_BASE)
model = cfg2["llm_model_gemini"].replace("models/", "")
for line in ["(시청자 '감자도리' 님 채팅) 이거 무슨 게임이에요?", "(시청자 '밤토리' 님 채팅) 지금 뭐 하는 중임?"]:
    t0 = time.time()
    r = cli.chat.completions.create(model=model, messages=[
        {"role": "system", "content": vt.build_system(cfg2)},
        {"role": "user", "content": [{"type": "text", "text": line},
                                     {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}]}])
    print(f"\n{line}\n → {r.choices[0].message.content.strip()}  ({time.time() - t0:.1f}초)")
