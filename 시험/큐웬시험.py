# -*- coding: utf-8 -*-
"""꼬순이 VTS 내 PC 대화 AI(Ollama + Qwen) 시험.
  python 큐웬시험.py 받기 [모델]      — 서버 켜고 모델 받기(진행 표시)
  python 큐웬시험.py 대답 [모델] [cpu|gpu|auto] — 대답 2개 + 그림 보고 말하기, 첫 글자까지·전체 시간
마이크·화면 캡처는 안 함(그림은 이 폴더의 창_고친뒤.png)."""
import base64
import copy
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vt  # noqa: E402

vt.setup_logging()


class FakeApp:
    def __init__(self, device):
        self.cfg = copy.deepcopy(vt.DEFAULTS)
        self.cfg["llm_local_device"] = device


cmd = sys.argv[1] if len(sys.argv) > 1 else "대답"
model = sys.argv[2] if len(sys.argv) > 2 else "qwen3.5:4b"
dev = sys.argv[3] if len(sys.argv) > 3 else "cpu"
L = vt.LocalLLM(FakeApp(dev))
L.ensure_server()
print("[서버] Ollama", L.version, "· 받아 둔 모델:", L.list_models())

if cmd == "받기":
    L.pull_async(model)
    last = None
    while model in L.pulling:
        s = L.pulling.get(model, "")
        key = s.split("(")[-1][:-3] if s.endswith("%)") else s  # 퍼센트 십의 자리 바뀔 때만
        key = key[:-1] if s.endswith("%)") and len(key) > 1 else key
        if key != last:
            print("[받기]", s, flush=True)
            last = key
        time.sleep(0.5)
    print("[받기] 끝 · 모델:", L.list_models())
    L.shutdown()  # 이 스크립트가 켠 서버는 끄고 나감(남으면 다음 시험이 그 서버를 그대로 씀)
    sys.exit(0)

system = vt.build_system(vt.DEFAULTS)
asks = ["꼬순아 안녕? 오늘 기분 어때?", "꼬순아, 월드 오브 탱크에서 경전차는 뭘 잘해?"]
for q in asks:
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": vt.strip_wake(q, vt.DEFAULTS)}]
    t0, first, out = time.time(), None, ""
    for d in L.chat_stream(model, msgs, lambda: True):
        if first is None:
            first = time.time() - t0
        out += d
    print(f"[대답] ({'GPU' if L._dev and L._dev[1] else 'CPU'}) 첫 글자 {first:.1f}초 · 전체 {time.time() - t0:.1f}초\n  나: {q}\n  꼬순이: {out.strip()}")

img = HERE / "창_고친뒤.png"
if img.exists():
    from PIL import Image
    im = Image.open(img).convert("RGB")
    im.thumbnail((1280, 1280))
    import io
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    b64 = base64.b64encode(buf.getvalue()).decode()
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": [
        {"type": "text", "text": vt.VISION_DEFAULT["ko"]},
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}]}]
    t0, first, out = time.time(), None, ""
    for d in L.chat_stream(model, msgs, lambda: True):
        if first is None:
            first = time.time() - t0
        out += d
    print(f"[화면 보기] 첫 글자 {first:.1f}초 · 전체 {time.time() - t0:.1f}초\n  꼬순이: {out.strip()}")
L.unload_async(model)
time.sleep(2)
L.shutdown()
print("[끝] 모델 내리고 서버 끔")
