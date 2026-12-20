"""Unit tests for adaptive 3-track late fusion (src/fusion.py)."""

from __future__ import annotations

import pytest

from src.fusion import compute_adaptive_weights, fuse_tracks
from src.schemas import (
    DEFAULT_AU_BACKEND,
    BodyDiveSummary,
    ClipMetadata,
    FrameBodyDive,
    FrameContact,
    FrameFacialPain,
    FrameQualityGate,
)


def _clip_meta() -> ClipMetadata:
    return ClipMetadata(
        video_path="test.mp4",
        fps=30.0,
        frame_count=30,
        width=640,
        height=360,
        duration_s=1.0,
    )


def _contact_frames(peak_score: float = 0.85, zone: str = "lower_body") -> list[FrameContact]:
    return [
        FrameContact(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 4),
            min_pair_distance_norm=0.2,
            pair_iou=0.2,
            closing_velocity_norm=0.8,
            contact_score=peak_score if i == 15 else 0.1,
            estimated_contact_zone=zone if i == 15 else "none",  # type: ignore[arg-type]
        )
        for i in range(30)
    ]


def test_compute_adaptive_weights() -> None:
    w_wide = compute_adaptive_weights("wide_angle_biomech_only", pose_coverage_ratio=1.0)
    assert w_wide["track1"] == pytest.approx(0.45)
    assert w_wide["track2"] == pytest.approx(0.55)
    assert w_wide["track3"] == pytest.approx(0.0)
    assert sum(w_wide.values()) == pytest.approx(1.0)

    w_close = compute_adaptive_weights("closeup_multimodal_3track", pose_coverage_ratio=1.0)
    assert w_close["track1"] == pytest.approx(0.35)
    assert w_close["track2"] == pytest.approx(0.40)
    assert w_close["track3"] == pytest.approx(0.25)
    assert sum(w_close.values()) == pytest.approx(1.0)

    # Low pose coverage scales down track 2 while keeping sum == 1.0
    w_low = compute_adaptive_weights("wide_angle_biomech_only", pose_coverage_ratio=0.4)
    assert w_low["track2"] < w_wide["track2"]
    assert w_low["track3"] == pytest.approx(0.0)
    assert sum(w_low.values()) == pytest.approx(1.0)


def test_fuse_tracks_wide_angle_disables_track3() -> None:
    gates = [
        FrameQualityGate(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 4),
            face_height_px=40.0,
            blur_score=60.0,
            gate_open=False,
            reject_reason="face_height_below_60px_gate_closed",
        )
        for i in range(30)
    ]
    dive_frames = [
        FrameBodyDive(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 4),
            pose_visibility=0.9,
            archers_bow_score=0.80 if i >= 18 else 0.1,
            torso_arch_deg=32.0 if i >= 18 else 6.0,
            arms_raised_nonprotective=(i >= 18),
            bilateral_knee_flex_deg=100.0 if i >= 18 else 160.0,
            hip_vertical_vel=0.4 if i >= 24 else 0.0,
            clutched_zone="head_face" if i >= 20 else "none",
            contact_clutch_mismatch=(i >= 20),
            frame_dive_cue_score=0.82 if i >= 18 else 0.1,
        )
        for i in range(30)
    ]
    summary = BodyDiveSummary(
        fall_onset_timestamp_s=0.98,
        contact_to_fall_latency_s=0.48,
        temporal_discontinuity_score=0.78,
        ballistic_exaggeration_score=0.62,
        peak_archers_bow_score=0.80,
        contact_clutch_mismatch_score=0.85,
        protective_reflex_deficit_score=0.75,
        pose_coverage_ratio=1.0,
        overall_body_dive_score=0.79,
    )
    report = fuse_tracks(
        clip_metadata=_clip_meta(),
        contact_frames=_contact_frames(peak_score=0.30, zone="lower_body"),
        contact_timestamp_s=0.5,
        contact_zone="lower_body",
        body_dive_frames=dive_frames,
        body_dive_summary=summary,
        quality_gate_frames=gates,
        facial_pain_frames=[],
        track3_facial_score=0.9,  # MUST be ignored when gate is closed
        gate_open_ratio=0.0,
    )
    assert report.operating_regime == "wide_angle_biomech_only"
    assert report.track3_facial_score is None
    assert any("Facial Track Disabled" in f for f in report.explanation_flags)
    assert any("High Archer's Bow + Contact-Clutch Mismatch" in f for f in report.explanation_flags)
    assert any("Delayed Collapse (+0.48s post-contact)" in f for f in report.explanation_flags)
    assert report.fused_simulation_risk_score >= 0.65


def test_fuse_tracks_closeup_genuine_pain_vs_incongruent() -> None:
    open_gates = [
        FrameQualityGate(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 4),
            face_height_px=150.0,
            yaw_deg=5.0,
            roll_deg=2.0,
            blur_score=150.0,
            gate_open=True,
        )
        for i in range(30)
    ]
    genuine_pains = [
        FrameFacialPain(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 4),
            au_backend=DEFAULT_AU_BACKEND,
            pspi_raw=1.5 if i < 15 else 6.0,
            pspi_effort_adjusted=0.0 if i < 15 else 4.5,
            mouth_open_mar=0.2 if i < 15 else 0.5,
            mouth_regularity_index=0.25,
        )
        for i in range(30)
    ]
    genuine_summary = BodyDiveSummary(
        fall_onset_timestamp_s=0.57,
        contact_to_fall_latency_s=0.07,
        temporal_discontinuity_score=0.10,
        ballistic_exaggeration_score=0.10,
        peak_archers_bow_score=0.12,
        contact_clutch_mismatch_score=0.0,
        protective_reflex_deficit_score=0.05,
        pose_coverage_ratio=1.0,
        overall_body_dive_score=0.09,
    )
    genuine_report = fuse_tracks(
        clip_metadata=_clip_meta(),
        contact_frames=_contact_frames(peak_score=0.92, zone="lower_body"),
        contact_timestamp_s=0.5,
        contact_zone="lower_body",
        body_dive_frames=[],
        body_dive_summary=genuine_summary,
        quality_gate_frames=open_gates,
        facial_pain_frames=genuine_pains,
        track3_facial_score=0.15,
        gate_open_ratio=1.0,
    )
    assert genuine_report.operating_regime == "closeup_multimodal_3track"
    assert genuine_report.track3_facial_score == pytest.approx(0.15)
    assert genuine_report.fused_simulation_risk_score < 0.25
    assert "Effort-Adjusted Pain Spike" in genuine_report.congruence_label

    # Over-regular mouth opening triggers flag + pre-emptive collapse flag
    reg_pains = [
        pf.model_copy(update={"mouth_regularity_index": 0.85, "pspi_effort_adjusted": 0.2})
        for pf in genuine_pains
    ]
    preemptive_summary = genuine_summary.model_copy(
        update={
            "fall_onset_timestamp_s": 0.25,
            "contact_to_fall_latency_s": -0.25,
            "temporal_discontinuity_score": 0.8,
        }
    )
    flagged = fuse_tracks(
        clip_metadata=_clip_meta(),
        contact_frames=_contact_frames(peak_score=0.40, zone="lower_body"),
        contact_timestamp_s=0.5,
        contact_zone="lower_body",
        body_dive_frames=[],
        body_dive_summary=preemptive_summary,
        quality_gate_frames=open_gates,
        facial_pain_frames=reg_pains,
        track3_facial_score=0.82,
        gate_open_ratio=1.0,
    )
    assert any("Over-regular Mouth Opening Pattern" in f for f in flagged.explanation_flags)
    assert any("Pre-emptive Collapse" in f for f in flagged.explanation_flags)
    assert flagged.fused_simulation_risk_score > genuine_report.fused_simulation_risk_score + 0.30
