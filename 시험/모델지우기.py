# -*- coding: utf-8 -*-
"""꼬순이 VTS 내 PC 모델 지우기: python 모델지우기.py <모델 이름> — Ollama 서버로 지우고 남은 목록·용량을 보여 준다."""
import copy
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import vt  # noqa: E402

vt.setup_logging()


class FakeApp:
    cfg = copy.deepcopy(vt.DEFAULTS)


L = vt.LocalLLM(FakeApp())
L.ensure_server()
for name in sys.argv[1:]:
    req = urllib.request.Request(f"http://{vt.LOCAL_LLM_HOST}/api/delete", data=json.dumps({"model": name}).encode(),
                                 method="DELETE", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print(f"[지움] {name} ({r.status})")
    except Exception as e:
        print(f"[실패] {name}: {vt.explain_error(e)}")
print("[남은 모델]", ", ".join(f"{m} {L.sizes.get(m, 0) / 1e9:.1f}GB" for m in L.list_models()))
L.shutdown()
