"""Merge a timestamped display snapshot from repository_dispatch."""
import json
import os
import time
from pathlib import Path

SCHEMA = {
    "leetcode": {"problem": str, "difficulty": str, "status": str, "attempts": int, "longest": int},
    "neetcode": {"problem": str, "difficulty": str, "status": str, "attempts": int, "longest": int},
    "monkeytype": {"level": int, "online": bool, "seen": int}
}


def merge(state, payload):
    service = payload["service"]
    allowed = SCHEMA[service]
    snapshot = payload["snapshot"]
    checked = snapshot["checked"]
    if type(checked) is not int or not 0 < checked <= time.time() + 60:
        raise ValueError("checked must be a UTC Unix timestamp in seconds")
    for key, value in snapshot.items():
        if key == "checked":
            continue
        if type(value) is not allowed.get(key):
            raise ValueError("Unexpected field or field type")
        if isinstance(value, str) and (len(value) > 140 or not value.isprintable()):
            raise ValueError("Invalid display string")
        if type(value) is int and value < 0:
            raise ValueError("Negative metric")
    if service == "monkeytype" and ("online" in snapshot) != ("seen" in snapshot):
        raise ValueError("Presence requires both seen and online")
    if checked > state.get(service, {}).get("checked", 0):
        state[service] = snapshot


if __name__ == "__main__":
    path = Path("data/supplement.json")
    state = json.loads(path.read_text())
    payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["client_payload"]
    merge(state, payload)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")
