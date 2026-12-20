"""End-to-end smoke test for src/pipeline.py."""

from __future__ import annotations

from pathlib import Path

import cv2

from src.pipeline import format_diagnostic_table, run_pipeline
from src.schemas import CaseReport


def test_run_pipeline_end_to_end_smoke(synthetic_video_path: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "pipeline_out"
    report, report_path, overlay_path = run_pipeline(
        input_video=synthetic_video_path,
        output_dir=out_dir,
        pose_model="lite",
        render_overlay=True,
    )

    assert report_path.exists()
    reloaded = CaseReport.from_json_file(report_path)
    assert reloaded.operating_regime == report.operating_regime
    assert reloaded.contact_timestamp_s == report.contact_timestamp_s

    assert overlay_path is not None and overlay_path.exists()
    for kf_name in ("keyframe_approach.jpg", "keyframe_contact.jpg", "keyframe_fall_peak.jpg"):
        assert (out_dir / kf_name).exists()
    cap = cv2.VideoCapture(str(overlay_path))
    try:
        assert cap.isOpened()
        count = 0
        while True:
            ok, _ = cap.read()
            if not ok:
                break
            count += 1
        assert count == 30
    finally:
        cap.release()

    diag = format_diagnostic_table(report)
    assert "Operating Regime" in diag
    assert "Contact Timestamp" in diag
    assert "Peak Archer's Bow Score" in diag
    assert "Facial Gate Open %" in diag
    assert "Congruence Label" in diag
