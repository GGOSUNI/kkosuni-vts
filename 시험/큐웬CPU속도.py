# -*- coding: utf-8 -*-
"""꼬순이 VTS 내 PC 대화 AI 속도·말투를 잰다(말동무 질문 3개 + 그림 보고 말하기 1개).
  python 큐웬CPU속도.py [cpu|gpu] qwen3.5:4b gemma4:e4b-it-qat ...   (장치를 안 적으면 cpu)
잰 값: 글 읽기(프롬프트) 초당 토큰, 말 만들기 초당 토큰, 첫 문장까지 시간, 전체 시간. 마이크·화면 캡처는 안 씀
(그림은 이 폴더의 창_고친뒤.png)."""
import base64
import io
import copy
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vt  # noqa: E402

vt.setup_logging()


args = sys.argv[1:]
DEVICE = args.pop(0) if args and args[0] in ("cpu", "gpu") else "cpu"


class FakeApp:
    def __init__(self):
        self.cfg = copy.deepcopy(vt.DEFAULTS)
        self.cfg["llm_local_device"] = DEVICE


L = vt.LocalLLM(FakeApp())
L.ensure_server()
print("[서버] Ollama", L.version, flush=True)
system = vt.build_system(vt.DEFAULTS)
asks = ["꼬순아 오늘 너무 피곤하다", "꼬순아, 저녁 뭐 먹을까?", "꼬순아 심심한데 아무 얘기나 해 줘"]
END = re.compile(r"[.!?~。！？…]\s")


def chat(model, msgs, extra=None):
    opts = L._options(model)
    opts.update(extra or {})
    body = {"model": model, "messages": msgs, "stream": True, "think": False, "keep_alive": "5m", "options": opts}
    req = urllib.request.Request(f"http://{vt.LOCAL_LLM_HOST}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0, first, out, last = time.time(), None, "", {}
    with urllib.request.urlopen(req, timeout=600) as r:
        for line in r:
            d = json.loads(line)
            out += d.get("message", {}).get("content", "")
            if first is None and END.search(out + " "):
                first = time.time() - t0
            if d.get("done"):
                last = d
    return out.strip(), time.time() - t0, first, last


img = HERE / "창_고친뒤.png"
b64 = None
if img.exists():
    from PIL import Image
    im = Image.open(img).convert("RGB")
    im.thumbnail((1280, 1280))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    b64 = base64.b64encode(buf.getvalue()).decode()

for model in args or ["qwen3.5:4b"]:
    if not L.has_model(model) and model not in L.list_models():
        print(f"[{model}] 아직 안 받음 — 건너뜀")
        continue
    t0 = time.time()
    chat(model, [{"role": "user", "content": "안녕"}], {"num_predict": 1})
    print(f"\n[{model}] {DEVICE.upper()} 로 불러오기 {time.time() - t0:.1f}초", flush=True)
    hist = [{"role": "system", "content": system}]
    for q in asks:
        msgs = hist + [{"role": "user", "content": vt.strip_wake(q, vt.DEFAULTS)}]
        out, total, first, st = chat(model, msgs)
        pe_n, pe_t = st.get("prompt_eval_count", 0), st.get("prompt_eval_duration", 1) / 1e9
        ev_n, ev_t = st.get("eval_count", 0), st.get("eval_duration", 1) / 1e9
        print(f"  글 읽기 {pe_n}토큰 {pe_n / max(pe_t, 1e-6):.0f}/초 · 말 만들기 {ev_n}토큰 {ev_n / max(ev_t, 1e-6):.1f}/초 · "
              f"첫 문장 {first if first is not None else total:.1f}초 · 전체 {total:.1f}초")
        print(f"  나: {q}\n  꼬순이: {out}", flush=True)
    if b64:
        msgs = hist + [{"role": "user", "content": vt.VISION_DEFAULT["ko"], "images": [b64]}]
        out, total, first, st = chat(model, msgs)
        print(f"  [화면 보기] 첫 문장 {first if first is not None else total:.1f}초 · 전체 {total:.1f}초\n  꼬순이: {out}", flush=True)
    L.unload_async(model)
    time.sleep(2)
L.shutdown()
print("\n[끝] 모델 내리고 서버 끔")
