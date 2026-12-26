# -*- coding: utf-8 -*-
"""시험 wav 를 내장 Whisper(CPU)로 받아써서 알아들을 수 있는지 확인(거르기 없이 날것으로)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np
import vt

class FakeApp:
    keys = {}
    def has(self, m): return vt.has_module(m)

x, sr = vt.read_wav_any(HERE / sys.argv[1])
print(f"[소리] {len(x)/sr:.2f}초, 최대 {np.abs(x).max():.3f}, RMS {np.sqrt((x**2).mean()):.4f}")
w = vt.LocalWhisper(FakeApp())
w._load("cpu")
a = np.clip(vt.resample(x, sr, 16000), -1, 1).astype(np.float32)
segs, info = w.model.transcribe(a, language="ko", beam_size=5, vad_filter=False, without_timestamps=True)
for s in segs:
    print(f"[받아쓰기] {s.text.strip()}  (no_speech {s.no_speech_prob:.2f}, logprob {s.avg_logprob:.2f})")
w.unload()
