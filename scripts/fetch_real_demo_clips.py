"""Download and trim two real open-license Wikimedia Commons demo clips.

Creates:
- assets/real_wide_match.mp4   (5s, 720p, real FIFA U-17 Women's World Cup match footage)
- assets/real_closeup_face.mp4 (5s, 480p, real frontal human face/expression footage)
- assets/SOURCES.md            (attribution & license details)
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "ContACT-Demo/0.1 (https://github.com/ArdaOnatAcar/ContACT)"

CLIPS = [
    {
        "title": "File:2018 FIFA U-17 Women's World Cup - New Zealand vs Canada - 22.webm",
        "output": Path("assets/real_wide_match.mp4"),
        "start_s": 2.0,
        "duration_s": 5.0,
        "scale_h": 720,
        "role": "Wide-angle real football match clip (validates Track 1 + Track 2 with Facial Gate CLOSED).",
    },
    {
        "title": "File:WIKITONGUES- John speaking English, Spanish, and Greek.webm",
        "output": Path("assets/real_closeup_face.mp4"),
        "start_s": 12.0,
        "duration_s": 5.0,
        "scale_h": 480,
        "role": "Close-up real human face clip (validates Track 3 Facial Optical Quality Gate OPEN + PSPI/MAR).",
    },
]


def _fetch_wikimedia_metadata(title: str) -> dict[str, str]:
    params = {
        "action": "query",
        "format": "json",
        "titles": title,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
    }
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    page = next(iter(pages.values()))
    ii = page.get("imageinfo", [{}])[0]
    meta = ii.get("extmetadata", {})
    return {
        "title": title,
        "url": str(ii.get("url", "")),
        "description_url": str(ii.get("descriptionurl", "")),
        "license": str(meta.get("LicenseShortName", {}).get("value", "CC")),
        "artist": str(meta.get("Artist", {}).get("value", "Wikimedia Commons contributor")),
    }


def _download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as fh:
        shutil.copyfileobj(resp, fh)


def _trim_with_ffmpeg(src: Path, dst: Path, start_s: float, duration_s: float, scale_h: int) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH.")
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-ss",
        f"{start_s:.2f}",
        "-i",
        str(src),
        "-t",
        f"{duration_s:.2f}",
        "-vf",
        f"fps=30,scale=-2:{scale_h}",
        "-c:v",
        "libx264",
        "-crf",
        "26",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-an",
        str(dst),
    ]
    subprocess.run(cmd, check=True)


def main() -> int:
    sources_lines = [
        "# Real Demo Clip Sources & Licenses",
        "",
        "Fetched from Wikimedia Commons via `scripts/fetch_real_demo_clips.py` (trimmed to 5s H.264 MP4, audio stripped).",
        "",
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        for idx, spec in enumerate(CLIPS):
            meta = _fetch_wikimedia_metadata(spec["title"])
            if not meta["url"]:
                raise RuntimeError(f"Could not resolve download URL for {spec['title']}")
            raw_path = tmp / f"raw_{idx}.webm"
            print(f"[DOWN] {spec['title']}")
            _download(meta["url"], raw_path)
            print(f"[TRIM] {spec['output']} ({spec['start_s']}s + {spec['duration_s']}s)")
            _trim_with_ffmpeg(
                raw_path,
                spec["output"],
                start_s=spec["start_s"],
                duration_s=spec["duration_s"],
                scale_h=spec["scale_h"],
            )
            size_mb = spec["output"].stat().st_size / (1024 * 1024)
            print(f"[DONE] {spec['output']} ({size_mb:.2f} MB)")

            sources_lines.extend(
                [
                    f"## `{spec['output'].as_posix()}`",
                    f"- **Wikimedia Title:** `{meta['title']}`",
                    f"- **License:** {meta['license']}",
                    f"- **Source Page:** {meta['description_url']}",
                    f"- **Role:** {spec['role']}",
                    "",
                ]
            )

    sources_path = Path("assets/SOURCES.md")
    sources_path.write_text("\n".join(sources_lines), encoding="utf-8")
    print(f"[DONE] {sources_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
