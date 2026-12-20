"""Download official MediaPipe Tasks model bundles into assets/models/."""

from __future__ import annotations

import argparse
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

MODEL_URLS: dict[str, str] = {
    "face_landmarker.task": (
        "https://storage.googleapis.com/mediapipe-models/"
        "face_landmarker/face_landmarker/float16/latest/face_landmarker.task"
    ),
    "pose_landmarker_full.task": (
        "https://storage.googleapis.com/mediapipe-models/"
        "pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task"
    ),
    "pose_landmarker_lite.task": (
        "https://storage.googleapis.com/mediapipe-models/"
        "pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"
    ),
}

MIN_VALID_SIZE_BYTES = 100 * 1024  # 100 KB sanity threshold


def download_file(url: str, destination: Path, force: bool = False) -> Path:
    """Download a model file atomically if missing or smaller than expected."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if (
        not force
        and destination.exists()
        and destination.stat().st_size >= MIN_VALID_SIZE_BYTES
    ):
        size_mb = destination.stat().st_size / (1024 * 1024)
        print(f"[SKIP] {destination} already exists ({size_mb:.2f} MB)")
        return destination

    tmp_path = destination.with_suffix(destination.suffix + ".tmp")
    print(f"[DOWN] {destination.name} <- {url}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "python-urllib/3.11"})
        with urllib.request.urlopen(req, timeout=120) as resp, tmp_path.open("wb") as fh:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                fh.write(chunk)
        size = tmp_path.stat().st_size
        if size < MIN_VALID_SIZE_BYTES:
            raise RuntimeError(
                f"Downloaded file {destination.name} is unexpectedly small ({size} bytes)."
            )
        os.replace(tmp_path, destination)
        print(f"[DONE] {destination} ({size / (1024 * 1024):.2f} MB)")
        return destination
    except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise RuntimeError(f"Failed to download {destination.name}: {exc}") from exc


def select_models(lite: bool = False, download_all: bool = False) -> list[str]:
    """Return ordered list of model filenames to download."""
    if download_all:
        return [
            "face_landmarker.task",
            "pose_landmarker_full.task",
            "pose_landmarker_lite.task",
        ]
    pose_model = "pose_landmarker_lite.task" if lite else "pose_landmarker_full.task"
    return ["face_landmarker.task", pose_model]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download official MediaPipe Tasks models into assets/models/."
    )
    parser.add_argument(
        "--lite",
        action="store_true",
        help="Download pose_landmarker_lite.task instead of pose_landmarker_full.task.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Download face_landmarker.task, pose_landmarker_full.task, and pose_landmarker_lite.task.",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path("assets/models"),
        help="Target directory for .task model files (default: assets/models).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download models even if valid local files already exist.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    targets = select_models(lite=args.lite, download_all=args.all)
    for filename in targets:
        try:
            download_file(
                url=MODEL_URLS[filename],
                destination=args.models_dir / filename,
                force=args.force,
            )
        except RuntimeError as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
