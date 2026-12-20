"""Download multi-angle real football foul sample clips from SoccerNet/sn-mvfoul (local only).

The downloaded clips are stored in assets/soccernet_samples/ (gitignored) for local
calibration and evaluation.
"""

from __future__ import annotations

import json
import shutil
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://raw.githubusercontent.com/SoccerNet/sn-mvfoul/main/VARS%20interface/dataset"
OUT_DIR = Path("assets/soccernet_samples")
USER_AGENT = "ContACT-Demo/0.1 (https://github.com/ArdaOnatAcar/ContACT)"


def _download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 1000:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as fh:
        shutil.copyfileobj(resp, fh)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ann_path = OUT_DIR / "annotations.json"
    _download(f"{BASE_URL}/annotations.json", ann_path)
    data = json.loads(ann_path.read_text(encoding="utf-8"))

    actions = data.get("Actions", {})
    print(f"Found {len(actions)} multi-angle foul incidents in SoccerNet sn-mvfoul sample set:")
    for aid, info in actions.items():
        match = str(info.get("UrlLocal", "")).split("\\")[-1]
        action_cls = info.get("Action class", "")
        bodypart = info.get("Bodypart", "")
        severity = info.get("Severity", "")
        for idx, clip in enumerate(info.get("Clips", [])):
            rel = f"action_{aid}/clip_{idx}.mp4"
            url = f"{BASE_URL}/{urllib.parse.quote(rel)}"
            dest = OUT_DIR / rel
            try:
                _download(url, dest)
            except urllib.error.HTTPError as exc:
                print(f"  [SKIP] {rel} ({exc.code})")
                continue
            size_mb = dest.stat().st_size / (1024 * 1024)
            cam = clip.get("Camera type", "")
            speed = clip.get("Replay speed", 1.0)
            print(
                f"  action_{aid}/clip_{idx}.mp4 ({size_mb:.2f} MB) | "
                f"{match} | {action_cls} ({bodypart}, sev={severity}) | {cam} | {speed}x"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
