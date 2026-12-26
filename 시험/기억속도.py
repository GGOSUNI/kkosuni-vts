# -*- coding: utf-8 -*-
"""꼬순이 VTS: 대화 기억이 쌓일수록 대답 전 '글 읽기'가 얼마나 늘어나는지 CPU 로 잰다.
꼬순이 앱이 쓰는 서버(11434)와 따로, 11435 포트에 Ollama 를 하나 더 띄워 시험하고 끈다.
  python 기억속도.py [모델] [swa]   — swa 를 붙이면 LLAMA_ARG_SWA_FULL=1 (Gemma 같은 SWA 모델의 앞부분 캐시 재사용)"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vt  # noqa: E402

model = sys.argv[1] if len(sys.argv) > 1 else "gemma4:e4b-it-qat"
swa = "swa" in sys.argv[2:]
HOST = "127.0.0.1:11435"
exe = vt.APP_DIR / "ollama" / "ollama.exe"
env = dict(os.environ, OLLAMA_HOST=HOST, OLLAMA_MODELS=str(exe.parent / "models"))
if swa:
    env["LLAMA_ARG_SWA_FULL"] = "1"
log = open(HERE / "기억속도_ollama.log", "w", encoding="utf-8", errors="replace")
proc = subprocess.Popen([str(exe), "serve"], stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                        env=env, cwd=str(exe.parent), creationflags=vt.NO_WINDOW)


def post(path, body, timeout=600):
    req = urllib.request.Request(f"http://{HOST}{path}", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


try:
    for _ in range(80):
        try:
            urllib.request.urlopen(f"http://{HOST}/api/version", timeout=1)
            break
        except Exception:
            time.sleep(0.25)
    opts = {"num_ctx": vt.LOCAL_CTX, "num_gpu": 0}
    system = vt.build_system(vt.DEFAULTS)
    asks = ["오늘 너무 피곤하다", "저녁 뭐 먹을까?", "라면 말고 다른 거", "그럼 김치찌개로 할게", "디저트는?", "고마워 꼬순아",
            "내일 비 온대", "우산 챙겨야겠다"]
    hist = []
    t0 = time.time()
    with post("/api/chat", {"model": model, "messages": [{"role": "user", "content": "안녕"}], "stream": False, "think": False,
                            "keep_alive": "2m", "options": {**opts, "num_predict": 1}}) as r:
        r.read()
    print(f"[{model}] CPU · SWA 전체 캐시 {'켬' if swa else '끔'} · 불러오기 {time.time() - t0:.1f}초", flush=True)
    for i, q in enumerate(asks, 1):
        msgs = [{"role": "system", "content": system}] + hist + [{"role": "user", "content": q}]
        t0 = time.time()
        with post("/api/chat", {"model": model, "messages": msgs, "stream": False, "think": False, "keep_alive": "2m",
                                "options": opts}) as r:
            d = json.loads(r.read())
        ans = d.get("message", {}).get("content", "").strip()
        pe, pt = d.get("prompt_eval_count", 0), d.get("prompt_eval_duration", 0) / 1e9
        print(f"  {i}번째(기억 {len(hist) // 2}번): 다시 읽은 글 {pe}토큰 {pt:.1f}초 · 전체 {time.time() - t0:.1f}초 — {ans[:40]}", flush=True)
        hist += [{"role": "user", "content": q}, {"role": "assistant", "content": ans}]
finally:
    try:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=10, creationflags=vt.NO_WINDOW)
    except Exception:
        pass
    log.close()
