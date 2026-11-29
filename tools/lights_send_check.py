#!/usr/bin/env python3
"""MP-2340 finish check (base ruling 29 Nov 2026): after the 9a4d33b merge, lights sent a NEW message_id and edited none.

Read-only on sink_state.json history of the lights-state branch (the cloud runner's send record).
rc 0 = a new message_id with ts after the merge, no message body changed under the same id
rc 1 = an existing message_id changed its body (edit) after the merge
rc 75 = no update since the merge yet
"""
import json
import subprocess
import sys

REPO = "/home/i/Downloads/Projects/lights"
MERGE_TS = 1795952786  # ff-merge of mpd/MP-2340 into main (lights reflog)
CRED = ["-c", "credential.useHttpPath=true", "-c", "credential.helper=/home/i/.claude/secrets/git-credential-github.sh"]


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, check=True, timeout=60).stdout


def lights(rev):
    try:
        return json.loads(git("show", f"{rev}:sink_state.json")).get("lights")
    except (subprocess.CalledProcessError, ValueError):
        return None


def main() -> int:
    git(*CRED, "fetch", "-q", "origin", "lights-state")
    revs = git("log", "--reverse", "--format=%H %ct", "origin/lights-state", "-n", "2000").split("\n")
    revs = [(h, int(t)) for h, t in (r.split() for r in revs if r)]
    bodies, new = {}, None
    for h, t in revs:
        m = lights(h)
        if not m:
            continue
        i, body = m["id"], m.get("dj")
        if t > MERGE_TS and i in bodies and bodies[i] != body:
            print(f"[send-check] message_id {i} edited at commit {h[:7]}")
            return 1
        if i not in bodies and m.get("ts", 0) > MERGE_TS:
            new = i
        bodies[i] = body
    if new is None:
        print("[send-check] no new lights message since the merge yet")
        return 75
    print(f"PASS lights-send: new message_id {new}, no edit since the merge")
    return 0


if __name__ == "__main__":
    sys.exit(main())
