"""End-to-end smoke test for src/pipeline.py."""

from __future__ import annotations

from pathlib import Path

import cv2

from src.pipeline import _select_keyframe_indices, format_diagnostic_table, run_pipeline
from src.schemas import (
    BodyDiveSummary,
    CaseReport,
    ClipMetadata,
    FrameBodyDive,
    FrameContact,
    FrameFacialPain,
    FrameQualityGate,
)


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


def _make_keyframe_test_report(regime: str) -> CaseReport:
    n = 60
    fps = 30.0
    contact_frames = [
        FrameContact(
            frame_idx=i,
            timestamp_s=round(i / fps, 4),
            min_pair_distance_norm=0.2,
            pair_iou=0.1,
            closing_velocity_norm=0.3,
            contact_score=0.8 if i == 20 else 0.1,
            estimated_contact_zone="torso" if i == 20 else "none",
        )
        for i in range(n)
    ]
    dive_frames = [
        FrameBodyDive(
            frame_idx=i,
            timestamp_s=round(i / fps, 4),
            pose_visibility=0.9,
            archers_bow_score=0.8 if i == 50 else 0.1,
            torso_arch_deg=15.0,
            arms_raised_nonprotective=False,
            bilateral_knee_flex_deg=160.0,
            hip_vertical_vel=0.0,
            clutched_zone="none",
            contact_clutch_mismatch=False,
            frame_dive_cue_score=0.95 if i == 50 else 0.1,
        )
        for i in range(n)
    ]
    gate_frames = [
        FrameQualityGate(
            frame_idx=i,
            timestamp_s=round(i / fps, 4),
            face_height_px=200.0 if 25 <= i <= 42 else 40.0,
            yaw_deg=5.0,
            pitch_deg=0.0,
            roll_deg=2.0,
            blur_score=60.0,
            gate_open=(25 <= i <= 42),
            reject_reason=None if (25 <= i <= 42) else "face_height_below_60px_gate_closed",
        )
        for i in range(n)
    ]
    pain_frames = [
        FrameFacialPain(
            frame_idx=i,
            timestamp_s=round(i / fps, 4),
            au_backend="mediapipe_proxy",
            pspi_raw=7.0 if i == 35 else 2.0,
            pspi_effort_adjusted=(4.8 if i == 35 else (9.9 if i == 55 else 0.5))
            if (25 <= i <= 42 or i == 55)
            else None,
            mouth_open_mar=0.2,
            mouth_regularity_index=None,
        )
        for i in range(n)
    ]
    return CaseReport(
        clip_metadata=ClipMetadata(
            video_path="synthetic.mp4",
            fps=fps,
            frame_count=n,
            width=640,
            height=360,
            duration_s=2.0,
        ),
        contact_timestamp_s=20 / fps,
        contact_zone="torso",
        operating_regime=regime,  # type: ignore[arg-type]
        track1_contact_score=0.8,
        track2_body_dive=BodyDiveSummary(
            fall_onset_timestamp_s=None,
            contact_to_fall_latency_s=None,
            temporal_discontinuity_score=0.0,
            ballistic_exaggeration_score=0.0,
            peak_archers_bow_score=0.8,
            contact_clutch_mismatch_score=0.0,
            protective_reflex_deficit_score=0.0,
            pose_coverage_ratio=0.9,
            overall_body_dive_score=0.4,
        ),
        track3_facial_score=0.3 if regime == "closeup_multimodal_3track" else None,
        gate_open_ratio=0.3 if regime == "closeup_multimodal_3track" else 0.0,
        fused_simulation_risk_score=0.4,
        congruence_label="test",
        explanation_flags=[],
        contact_frames=contact_frames,
        body_dive_frames=dive_frames,
        quality_gate_frames=gate_frames,
        facial_pain_frames=pain_frames,
    )


def test_select_keyframe_indices_prefers_open_gate_pspi_on_closeup() -> None:
    closeup = _make_keyframe_test_report("closeup_multimodal_3track")
    _, contact_idx, peak_idx = _select_keyframe_indices(closeup, 30.0)
    assert contact_idx == 20
    # Must choose frame 35 (gate open, pspi_effort_adjusted=4.8), ignoring
    # frame 55 (gate closed, pspi=9.9) and frame 50 (dive peak, gate closed).
    assert peak_idx == 35

    wide = _make_keyframe_test_report("wide_angle_biomech_only")
    _, wide_contact_idx, wide_peak_idx = _select_keyframe_indices(wide, 30.0)
    assert wide_contact_idx == 20
    assert wide_peak_idx == 50


def test_run_pipeline_external_contact_anchor_on_single_player_clip(
    synthetic_video_path: Path, tmp_path: Path
) -> None:
    report, _, _ = run_pipeline(
        input_video=synthetic_video_path,
        output_dir=tmp_path / "anchored_out",
        pose_model="lite",
        render_overlay=False,
        contact_timestamp_override=0.5,
        contact_zone_override="head_face",
    )
    assert abs(report.contact_timestamp_s - 0.5) < 1e-6
    assert report.contact_zone == "head_face"
    assert report.track1_contact_score >= 0.80
    assert any(
        "impact timestamp anchored externally at 0.50s (head_face)" in flag
        for flag in report.explanation_flags
    )
