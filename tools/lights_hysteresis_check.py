#!/usr/bin/env python3
"""cases by plan/owner, 2026-11-27, incident MP-2325 (base ruling MP-2327)

A changed schedule alerts only once two consecutive ticks agree on it; a change touching an outage window that starts
within 60 min alerts at once. (1) Replay of the 27 Nov flip sequence A,B,A,B (16:16, 16:35, 16:56, 17:15 Kyiv) on the
live tick(): exactly 1 send in total. (2) Immediate case: a window that starts in 30 min is sent on the first tick.
(3) A window 3 h away is held on tick 1 and sent on tick 2. Telegram HTTP layer stubbed. Exit 0 = all pass.
"""
import datetime as dt
import json
import os
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
A = "000000000000000011111111111111100000011111111000"
B = "000000000000000011111111111111000000011111111000"
PRIOR = "000000000000000011111111111111000000000000000000"
DAY = "2026-11-27"
ON = "0" * 48
SOON = "0" * 36 + "1" * 4 + "0" * 8      # 18:00-20:00
LATER = "0" * 40 + "1" * 4 + "0" * 4     # 20:00-22:00

tmp = tempfile.mkdtemp(prefix="lights-hyst-")
for k in [k for k in os.environ if k.startswith("TELEGRAM_")]:
    del os.environ[k]
os.environ.update(HOME=tmp, LIGHTS_STATE=tmp, TELEGRAM_BOT_TOKEN="dry", TELEGRAM_OWNER_CHAT_ID="1",
                  TELEGRAM_API_BASE="http://127.0.0.1:9")
sys.path.insert(0, str(ROOT))
import lights  # noqa: E402
import sink  # noqa: E402

calls = []


def fake_api(method, payload, **kw):
    calls.append(method)
    return {"ok": True, "result": {"message_id": len(calls), "username": sink.registry()["bot"]}}


sink._bot_call_raw = fake_api
failed = []


def run(name, prior, ticks, want):
    box = Path(tmp, name)
    box.mkdir()
    lights.STATE_DIR, lights.STATE, lights.LOG = box, box / "state.json", box / "lights.log"
    lights.STATE.write_text(json.dumps({"sched": {DAY: prior}, "sent": {f"morning:{DAY}": f"{DAY}T09:15:00+02:00"},
                                        "fail": 0, "card_key": f"0|{prior}|"}))
    got = []
    for hhmm, slots in ticks:
        at = dt.datetime.fromisoformat(f"{DAY}T{hhmm}:00+02:00").astimezone(lights.KYIV)
        lights.now = lambda: at
        sink.time = types.SimpleNamespace(time=at.timestamp, sleep=lambda s: None)
        lights.fetch_all = lambda s=slots: ({"alerts": {DAY: s}}, {})
        before = len(calls)
        if lights.tick(False):
            sys.exit("[FATAL] tick failed")
        got.append(len([m for m in calls[before:] if m.startswith("send")]))
    ok = got == want
    print(f"[hysteresis] {name}: sends per tick {got} (expected {want}) {'ok' if ok else 'FAIL'}")
    if not ok:
        failed.append(name)


run("replay-27nov", PRIOR, [("16:16", A), ("16:35", B), ("16:56", A), ("17:15", B)], [0, 1, 0, 0])
run("immediate-within-60min", ON, [("17:30", SOON), ("17:50", SOON)], [1, 0])
run("held-then-agreed", ON, [("15:00", LATER), ("15:20", LATER)], [0, 1])
run("flip-not-agreed", ON, [("15:00", LATER), ("15:20", ON), ("15:40", LATER)], [0, 0, 0])
sys.exit(1 if failed else 0)
