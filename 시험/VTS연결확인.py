# -*- coding: utf-8 -*-
"""꼬순이 VTS 직접 립싱크 점검 — 허용 창은 띄우지 않는다.
  1) 꼬순이의 작은 웹소켓으로 VTube Studio API 에 붙어 상태만 묻기(APIStateRequest, 허가 필요 없음)
  2) VTS 모델 설정(.vtube.json)마다 입을 움직이는 입력 이름 읽기
  3) 입 열림 곡선 계산이 도는지(가짜 소리)"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np  # noqa: E402

import vt  # noqa: E402

port = 8001
try:
    ws = vt.MiniWebSocket("127.0.0.1", port, timeout=2)
    ws.settimeout(3)
    d = vt.VTSLink._recv_for(ws, vt.VTSLink._send_req(ws, "APIStateRequest"))
    print(f"[1] VTS API 붙음 ✓ — VTS {d.get('vTubeStudioVersion')} · API 켜짐 {d.get('active')} · 허가됨 {d.get('currentSessionAuthenticated')}")
    ws.close()
except Exception as e:
    print("[1] VTS API 에 못 붙음:", vt.explain_error(e))

exe = None
if vt.psutil:
    for p in vt.psutil.process_iter(["name", "exe"]):
        if (p.info.get("name") or "").lower() == "vtube studio.exe":
            exe = p.info.get("exe")
            break
print("[2] VTS 위치:", exe or "(안 켜져 있음)")
if exe:
    base = Path(exe).parent / "VTube Studio_Data" / "StreamingAssets" / "Live2DModels"
    for f in sorted(base.rglob("*.vtube.json")):
        mouth, why = vt.vts_model_mouth({"vtsModelName": f.name})
        print(f"    {f.name}: 입 → {', '.join(f'{n}({lo:g}~{hi:g})' for n, lo, hi in mouth)}{' — ' + why if why else ''}")

sr = 24000
t = np.arange(int(sr * 1.2)) / sr
x = (np.sin(2 * np.pi * 220 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t)) * 0.3).astype(np.float32)
env = vt.mouth_envelope(x, 480)
print(f"[3] 입 곡선: 조각 {len(env)}개 · 최소 {env.min():.2f} · 최대 {env.max():.2f} · 처음 10개 {np.round(env[:10], 2).tolist()}")
