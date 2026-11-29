#!/usr/bin/env python3
"""MP-2340 finish check (base ruling 29 Nov 2026), read-only on the send log (sent.tsv).

--since-summary: take the newest morning/evening summary group of lights rows (key contains morning|evening|summary).
rc 0  = it has a 'sent' row with a message_id and NO 'edited' row for that key
rc 1  = the summary was edited (or has no sent row)
rc 75 = no summary row yet, retry later
"""
import os
import sys
from pathlib import Path

LOG = Path(os.getenv("LIGHTS_SENT_TSV", str(Path.home() / ".cache/alerts/sent.tsv")))
KEYS = ("morning", "evening", "summary")


def main() -> int:
    if "--since-summary" not in sys.argv[1:]:
        print("usage: lights_send_check.py --since-summary")
        return 2
    rows = []
    if LOG.exists():
        for ln in LOG.read_text(encoding="utf-8").splitlines():
            p = ln.split("\t")
            if len(p) >= 5 and p[1] == "lights" and p[2] in ("sent", "edited", "merged") and any(k in p[4] for k in KEYS):
                rows.append(p)
    if not rows:
        print("[send-check] no morning/evening summary in the send log yet")
        return 75
    key = rows[-1][4]
    grp = [r for r in rows if r[4] == key]
    sent = [r for r in grp if r[2] == "sent" and r[3].strip()]
    edited = [r for r in grp if r[2] == "edited"]
    print(f"[send-check] key={key} sent={[r[3] for r in sent]} edited={len(edited)}")
    return 0 if sent and not edited else 1


if __name__ == "__main__":
    sys.exit(main())
