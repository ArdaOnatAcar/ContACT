"""Schema validation and synthetic fixture smoke tests for Phase 1."""

from __future__ import annotations

from pathlib import Path

import cv2
import pytest
from pydantic import ValidationError

from src.schemas import (
    DEAD_MEDIAPIPE_BLENDSHAPES,
    DEFAULT_AU_BACKEND,
    BodyDiveSummary,
    CaseReport,
    ClipMetadata,
    FacialAUScores,
    FrameBodyDive,
    FrameContact,
    FrameFacialPain,
    FrameQualityGate,
    PlayerROI,
)


def test_dead_blendshapes_and_default_backend() -> None:
    assert DEFAULT_AU_BACKEND == "mediapipe_proxy"
    assert DEAD_MEDIAPIPE_BLENDSHAPES == frozenset(
        {"cheekPuff", "tongueOut", "jawForward", "jawRight"}
    )


def test_player_roi_validates_box_ordering() -> None:
    roi = PlayerROI(
        frame_idx=0,
        bbox_xyxy=(10.0, 20.0, 50.0, 100.0),
        padded_bbox_xyxy=(0.0, 0.0, 64.0, 128.0),
        track_id=7,
        confidence=0.91,
    )
    assert roi.track_id == 7

    with pytest.raises(ValidationError):
        PlayerROI(
            frame_idx=0,
            bbox_xyxy=(50.0, 20.0, 10.0, 100.0),  # x2 < x1
            padded_bbox_xyxy=(0.0, 0.0, 64.0, 128.0),
            track_id=7,
            confidence=0.91,
        )

    with pytest.raises(ValidationError):
        PlayerROI(
            frame_idx=0,
            bbox_xyxy=(10.0, 20.0, 50.0, 100.0),
            padded_bbox_xyxy=(0.0, 120.0, 64.0, 80.0),  # y2 < y1
            track_id=7,
            confidence=0.91,
        )


def test_frame_contact_rejects_invalid_zone_and_score() -> None:
    with pytest.raises(ValidationError):
        FrameContact(
            frame_idx=1,
            timestamp_s=0.03,
            min_pair_distance_norm=0.2,
            pair_iou=0.1,
            closing_velocity_norm=0.4,
            contact_score=1.5,  # > 1.0
            estimated_contact_zone="lower_body",
        )

    with pytest.raises(ValidationError):
        FrameContact(
            frame_idx=1,
            timestamp_s=0.03,
            min_pair_distance_norm=0.2,
            pair_iou=0.1,
            closing_velocity_norm=0.4,
            contact_score=0.5,
            estimated_contact_zone="shoulder",  # type: ignore[arg-type]
        )


def test_frame_body_dive_requires_33_landmarks_when_present() -> None:
    valid = FrameBodyDive(
        frame_idx=2,
        timestamp_s=0.06,
        pose_visibility=0.8,
        archers_bow_score=0.4,
        torso_arch_deg=18.0,
        arms_raised_nonprotective=False,
        bilateral_knee_flex_deg=140.0,
        hip_vertical_vel=0.1,
        clutched_zone="none",
        contact_clutch_mismatch=False,
        frame_dive_cue_score=0.3,
        landmarks_2d_fullframe=[(0.5, 0.5, 0.8)] * 33,
    )
    assert valid.landmarks_2d_fullframe is not None
    assert len(valid.landmarks_2d_fullframe) == 33

    with pytest.raises(ValidationError):
        FrameBodyDive(
            frame_idx=2,
            timestamp_s=0.06,
            pose_visibility=0.8,
            archers_bow_score=0.4,
            torso_arch_deg=18.0,
            arms_raised_nonprotective=False,
            bilateral_knee_flex_deg=140.0,
            hip_vertical_vel=0.1,
            clutched_zone="none",
            contact_clutch_mismatch=False,
            frame_dive_cue_score=0.3,
            landmarks_2d_fullframe=[(0.5, 0.5, 0.8)] * 12,
        )


def test_frame_quality_gate_reject_reason_rules() -> None:
    with pytest.raises(ValidationError):
        FrameQualityGate(
            frame_idx=0,
            timestamp_s=0.0,
            face_height_px=45.0,
            blur_score=50.0,
            gate_open=False,
            reject_reason=None,
        )

    opened = FrameQualityGate(
        frame_idx=0,
        timestamp_s=0.0,
        face_height_px=140.0,
        yaw_deg=5.0,
        pitch_deg=1.0,
        roll_deg=2.0,
        blur_score=120.0,
        gate_open=True,
        reject_reason="should_be_cleared",
    )
    assert opened.reject_reason is None


def test_wide_angle_regime_forbids_track3_facial_score() -> None:
    meta = ClipMetadata(
        video_path="clip.mp4",
        fps=30.0,
        frame_count=30,
        width=320,
        height=240,
        duration_s=1.0,
    )
    summary = BodyDiveSummary(
        temporal_discontinuity_score=0.5,
        ballistic_exaggeration_score=0.5,
        peak_archers_bow_score=0.5,
        contact_clutch_mismatch_score=0.5,
        protective_reflex_deficit_score=0.5,
        pose_coverage_ratio=0.9,
        overall_body_dive_score=0.5,
    )
    with pytest.raises(ValidationError):
        CaseReport(
            clip_metadata=meta,
            contact_timestamp_s=0.5,
            contact_zone="lower_body",
            operating_regime="wide_angle_biomech_only",
            track1_contact_score=0.7,
            track2_body_dive=summary,
            track3_facial_score=0.4,  # forbidden when wide angle
            gate_open_ratio=0.0,
            fused_simulation_risk_score=0.6,
            congruence_label="test",
        )


def test_facial_au_and_pain_models() -> None:
    aus = FacialAUScores(
        au4=1.0,
        au6=0.5,
        au7=0.8,
        au9=0.3,
        au10=0.4,
        au43=0.2,
        backend_name=DEFAULT_AU_BACKEND,
    )
    assert aus.backend_name == "mediapipe_proxy"

    pain = FrameFacialPain(
        frame_idx=15,
        timestamp_s=0.5,
        au_backend=DEFAULT_AU_BACKEND,
        pspi_raw=2.4,
        pspi_effort_adjusted=1.1,
        mouth_open_mar=0.35,
        mouth_regularity_index=0.2,
    )
    assert pain.pspi_effort_adjusted == pytest.approx(1.1)


def test_case_report_json_roundtrip(
    tmp_path: Path,
    sample_wide_angle_report: CaseReport,
    sample_closeup_report: CaseReport,
) -> None:
    for name, report in [
        ("wide.json", sample_wide_angle_report),
        ("closeup.json", sample_closeup_report),
    ]:
        raw = report.model_dump_json()
        restored_mem = CaseReport.model_validate_json(raw)
        assert restored_mem == report

        out_path = report.to_json_file(tmp_path / name)
        assert out_path.exists()
        restored_disk = CaseReport.from_json_file(out_path)
        assert restored_disk == report


def test_synthetic_video_fixture_readable(synthetic_video_path: Path) -> None:
    assert synthetic_video_path.exists()
    cap = cv2.VideoCapture(str(synthetic_video_path))
    try:
        assert cap.isOpened()
        frames = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            assert frame.shape == (240, 320, 3)
            frames += 1
        assert frames == 30
    finally:
        cap.release()


def test_mock_contact_frames_peak_at_half_second(
    mock_contact_frames: list[FrameContact],
) -> None:
    assert len(mock_contact_frames) == 30
    peak = max(mock_contact_frames, key=lambda fc: fc.contact_score)
    assert peak.frame_idx == 15
    assert peak.timestamp_s == pytest.approx(0.5)
    assert peak.estimated_contact_zone == "lower_body"
    assert peak.target_roi is not None
