# -*- coding: utf-8 -*-
"""꼬순이 VTS 테토 목소리 시험: 문장 몇 개를 테토로 읽혀 wav 로 남기고 걸린 시간을 적는다.
마이크·API 키·GPU 를 쓰지 않는다(OpenUtau 는 CPU)."""
import copy
import sys
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402

import vt  # noqa: E402


class FakeApp:
    keys = {"OpenAI": "", "Google": ""}

    def has(self, mod):
        return vt.has_module(mod)


def save(x, sr, path):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


voice = vt.Voice(FakeApp())
cfg = copy.deepcopy(vt.DEFAULTS)
cfg["tts_engine"] = "teto"
info, why = vt.find_openutau("")
print("[찾기]", info["singer"] if info else why)

lines = sys.argv[1:] or [
    "안녕! 나 꼬순이야. 목소리 잘 들려?",
    "오늘 방송도 재밌게 해 보자, 알았지~",
    "지금 화면에 탱크가 세 대 보여. 왼쪽 거 조심해!",
]
parts, sr0 = [], None
for i, text in enumerate(lines, 1):
    t0 = time.time()
    x, sr = voice.synthesize(text, cfg)
    dt = time.time() - t0
    print(f"[테토] {i}: {len(x) / sr:.2f}초 분량, {sr}Hz, 만드는 데 {dt:.2f}초 — {text}")
    parts.append(x)
    sr0 = sr
gap = np.zeros(int(sr0 * 0.6), np.float32)
allx = np.concatenate([np.concatenate([p, gap]) for p in parts])
out = HERE / ("테토_한마디.wav" if sys.argv[1:] else "테토_말하기_시험.wav")
save(allx, sr0, out)
print("[저장]", out.name)
