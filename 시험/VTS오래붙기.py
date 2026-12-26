# -*- coding: utf-8 -*-
"""꼬순이 VTS: VTS API 에 붙은 채 2분 넘게 쉬어도 안 끊기는지(핑에 바로 답하는지) 본다.
저장된 허가(keyring)로만 붙는다 — 허용 창은 띄우지 않는다. 입 값은 안 넣는다."""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import keyring  # noqa: E402

import vt  # noqa: E402

token = keyring.get_password(vt.KEYRING_SERVICE, vt.VTS_TOKEN_KEY) or ""
if not token:
    sys.exit("허가가 아직 없어요 — 꼬순이에서 [VTS 연결] 후 [허용] 먼저")
ws = vt.MiniWebSocket("127.0.0.1", 8001, timeout=3)
link = vt.VTSLink.__new__(vt.VTSLink)
ok = vt.VTSLink._auth(link, ws, token)
print("[붙음] 허가", "✓" if ok else "✗", flush=True)
t0 = next_check = time.time()
secs = float(sys.argv[1]) if len(sys.argv) > 1 else 135
try:
    while time.time() - t0 < secs:
        ws.poll()
        if time.time() >= next_check:
            m = vt.VTSLink._recv_for(ws, vt.VTSLink._send_req(ws, "CurrentModelRequest"))
            next_check += 15
            print(f"[{time.time() - t0:5.0f}초] 아직 붙어 있음 · 모델 {m.get('modelName')}", flush=True)
        time.sleep(0.02)
    print(f"[끝] {secs:.0f}초 동안 안 끊김 ✓")
except Exception as e:
    print(f"[끊김] {time.time() - t0:.0f}초에: {vt.explain_error(e)}")
finally:
    ws.close()
