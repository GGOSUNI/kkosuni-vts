# -*- coding: utf-8 -*-
"""꼬순이 VTS 엔진 왕복 시험: Supertonic 으로 읽고 → wav 저장 → 내장 Whisper 로 받아쓰기.
마이크·API 키 없이 목소리/받아쓰기 엔진만 확인한다. 결과 wav 는 이 폴더에 남는다."""
import copy
import inspect
import logging
import sys
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402

import vt  # noqa: E402

vt.setup_logging()
sh = logging.StreamHandler(sys.stdout)
sh.setLevel(logging.INFO)
vt.log.addHandler(sh)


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


app = FakeApp()
voice = vt.Voice(app)
cfg = copy.deepcopy(vt.DEFAULTS)
text = vt.TEST_TEXT["ko"] + " 오늘 방송도 재밌게 해 보자."

results = []
for label, pitch, speed in [("기본", 0, 100), ("음높이+3_속도120", 3, 120)]:
    cfg["pitch"], cfg["speed"] = pitch, speed
    t0 = time.time()
    x, sr = voice.synthesize(text, cfg)
    dt = time.time() - t0
    out = HERE / f"supertonic_{label}.wav"
    save(x, sr, out)
    print(f"[목소리] {label}: {len(x) / sr:.2f}초 분량, {sr}Hz, 만드는 데 {dt:.1f}초 → {out.name}")
    results.append((label, x, sr))

if voice._super is not None:
    print("[참고] synthesize 인자:", list(inspect.signature(voice._super.synthesize).parameters))
    print("[참고] sample_rate 속성:", getattr(voice._super, "sample_rate", None))

w = vt.LocalWhisper(app)
w._load("cuda")
for label, x, sr in results:
    a16 = (np.clip(vt.resample(x, sr, 16000), -1, 1) * 32767).astype(np.int16)
    t0 = time.time()
    got = w.transcribe(a16, "ko", "꼬순아 화면 봐")
    print(f"[받아쓰기] {label}: \"{got}\" ({time.time() - t0:.2f}초, {w.device})")
w.unload()
print("[원문]", text)
