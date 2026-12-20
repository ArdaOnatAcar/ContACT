"""Precomputed demo presets and CaseReport loader for the Streamlit UI."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from src.schemas import (
    DEFAULT_AU_BACKEND,
    BodyDiveSummary,
    CaseReport,
    ClipMetadata,
    FrameBodyDive,
    FrameContact,
    FrameFacialPain,
    FrameQualityGate,
)


def _build_wide_angle_dive_preset() -> CaseReport:
    fps = 30.0
    n_frames = 90
    contact_idx = 30  # 1.0s
    fall_idx = 44  # 1.47s (+0.47s delayed collapse)

    contact_frames: list[FrameContact] = []
    dive_frames: list[FrameBodyDive] = []
    gate_frames: list[FrameQualityGate] = []
    pain_frames: list[FrameFacialPain] = []

    for i in range(n_frames):
        ts = round(i / fps, 4)
        c_score = float(np.exp(-0.5 * ((i - contact_idx) / 3.5) ** 2))
        contact_frames.append(
            FrameContact(
                frame_idx=i,
                timestamp_s=ts,
                min_pair_distance_norm=round(float(0.08 + abs(i - contact_idx) * 0.025), 4),
                pair_iou=round(float(max(0.0, 0.28 - abs(i - contact_idx) * 0.04)), 4),
                closing_velocity_norm=round(float(0.45 if i < contact_idx else -0.20), 4),
                contact_score=round(c_score, 4),
                estimated_contact_zone="lower_body" if abs(i - contact_idx) <= 5 else "none",
            )
        )

        bow = float(0.84 * np.exp(-0.5 * ((i - 48) / 8.0) ** 2)) if i >= 34 else 0.10
        mismatch = i >= 46
        dive_frames.append(
            FrameBodyDive(
                frame_idx=i,
                timestamp_s=ts,
                pose_visibility=0.89,
                archers_bow_score=round(bow, 4),
                torso_arch_deg=round(10.0 + bow * 36.0, 2),
                arms_raised_nonprotective=(i >= 36),
                bilateral_knee_flex_deg=round(165.0 - bow * 70.0, 2),
                hip_vertical_vel=round(0.48 if i >= fall_idx else (-0.30 if 35 <= i < fall_idx else 0.0), 4),
                clutched_zone="head_face" if mismatch else "none",
                contact_clutch_mismatch=mismatch,
                frame_dive_cue_score=round(float(min(1.0, 0.55 * bow + (0.25 if mismatch else 0.0))), 4),
            )
        )

        gate_frames.append(
            FrameQualityGate(
                frame_idx=i,
                timestamp_s=ts,
                face_height_px=round(float(32.0 + 4.0 * np.sin(i * 0.2)), 2),
                yaw_deg=21.0,
                pitch_deg=5.0,
                roll_deg=4.0,
                blur_score=58.0,
                gate_open=False,
                reject_reason="face_height_below_60px_gate_closed",
            )
        )

        pain_frames.append(
            FrameFacialPain(
                frame_idx=i,
                timestamp_s=ts,
                au_backend=DEFAULT_AU_BACKEND,
                pspi_raw=None,
                pspi_effort_adjusted=None,
                mouth_open_mar=None,
                mouth_regularity_index=None,
            )
        )

    return CaseReport(
        clip_metadata=ClipMetadata(
            video_path="assets/demo_wide_angle.mp4",
            fps=fps,
            frame_count=n_frames,
            width=1280,
            height=720,
            duration_s=3.0,
        ),
        contact_timestamp_s=1.0,
        contact_zone="lower_body",
        operating_regime="wide_angle_biomech_only",
        track1_contact_score=0.82,
        track2_body_dive=BodyDiveSummary(
            fall_onset_timestamp_s=round(fall_idx / fps, 4),
            contact_to_fall_latency_s=round((fall_idx - contact_idx) / fps, 4),
            temporal_discontinuity_score=0.77,
            ballistic_exaggeration_score=0.69,
            peak_archers_bow_score=0.84,
            contact_clutch_mismatch_score=0.88,
            protective_reflex_deficit_score=0.82,
            pose_coverage_ratio=0.92,
            overall_body_dive_score=0.81,
        ),
        track3_facial_score=None,
        gate_open_ratio=0.0,
        fused_simulation_risk_score=0.81,
        congruence_label="Review Prompt: Elevated Body-Language Anomaly (Facial Gate Closed)",
        explanation_flags=[
            "Facial Track Disabled — Optical Quality Gate Closed; relying on Contact + Body-Language Dive",
            "High Archer's Bow + Contact-Clutch Mismatch (lower_body contact -> head_face clutch)",
            "Delayed Collapse (+0.47s post-contact)",
            "Non-protective elevated arms during fall phase",
        ],
        contact_frames=contact_frames,
        body_dive_frames=dive_frames,
        quality_gate_frames=gate_frames,
        facial_pain_frames=pain_frames,
    )


def _build_closeup_genuine_pain_preset() -> CaseReport:
    fps = 30.0
    n_frames = 90
    contact_idx = 30  # 1.0s
    fall_idx = 32  # 1.07s (+0.07s immediate natural reaction)

    contact_frames: list[FrameContact] = []
    dive_frames: list[FrameBodyDive] = []
    gate_frames: list[FrameQualityGate] = []
    pain_frames: list[FrameFacialPain] = []

    for i in range(n_frames):
        ts = round(i / fps, 4)
        c_score = float(np.exp(-0.5 * ((i - contact_idx) / 3.0) ** 2))
        contact_frames.append(
            FrameContact(
                frame_idx=i,
                timestamp_s=ts,
                min_pair_distance_norm=round(float(0.05 + abs(i - contact_idx) * 0.03), 4),
                pair_iou=round(float(max(0.0, 0.36 - abs(i - contact_idx) * 0.05)), 4),
                closing_velocity_norm=round(float(1.15 if i < contact_idx else -0.10), 4),
                contact_score=round(c_score, 4),
                estimated_contact_zone="lower_body" if abs(i - contact_idx) <= 5 else "none",
            )
        )

        dive_frames.append(
            FrameBodyDive(
                frame_idx=i,
                timestamp_s=ts,
                pose_visibility=0.94,
                archers_bow_score=0.14 if i >= fall_idx else 0.08,
                torso_arch_deg=8.0,
                arms_raised_nonprotective=False,
                bilateral_knee_flex_deg=148.0,
                hip_vertical_vel=round(0.42 if i >= fall_idx else 0.0, 4),
                clutched_zone="lower_body" if i >= 38 else "none",
                contact_clutch_mismatch=False,
                frame_dive_cue_score=0.12 if i >= fall_idx else 0.08,
            )
        )

        is_open = 10 <= i < 82  # 72 contiguous open frames (80%)
        gate_frames.append(
            FrameQualityGate(
                frame_idx=i,
                timestamp_s=ts,
                face_height_px=round(float(168.0 + 6.0 * np.sin(i * 0.15)), 2) if is_open else 88.0,
                yaw_deg=round(float(6.0 * np.sin(i * 0.1)), 2),
                pitch_deg=3.0,
                roll_deg=2.5,
                blur_score=165.0 if is_open else 34.0,
                gate_open=is_open,
                reject_reason=None if is_open else "face_height_warn_60_to_100px_gate_closed",
            )
        )

        if is_open:
            # Effort baseline ~1.6 before contact, sharp involuntary pain spike after contact
            if i < contact_idx:
                pspi_raw = 1.6 + 0.15 * float(np.sin(i * 0.6))
                mar = 0.18 + 0.02 * float(np.sin(i * 0.9))
            else:
                spike = 5.4 * float(np.exp(-0.5 * ((i - 42) / 10.0) ** 2))
                pspi_raw = 1.6 + spike
                # Jagged involuntary mouth opening pattern
                mar = 0.28 + 0.24 * abs(float(np.sin(i * 0.75)))
            pain_frames.append(
                FrameFacialPain(
                    frame_idx=i,
                    timestamp_s=ts,
                    au_backend=DEFAULT_AU_BACKEND,
                    pspi_raw=round(pspi_raw, 4),
                    pspi_effort_adjusted=round(pspi_raw - 1.6, 4),
                    mouth_open_mar=round(mar, 4),
                    mouth_regularity_index=0.21,
                )
            )
        else:
            pain_frames.append(
                FrameFacialPain(
                    frame_idx=i,
                    timestamp_s=ts,
                    au_backend=DEFAULT_AU_BACKEND,
                    pspi_raw=None,
                    pspi_effort_adjusted=None,
                    mouth_open_mar=None,
                    mouth_regularity_index=None,
                )
            )

    return CaseReport(
        clip_metadata=ClipMetadata(
            video_path="assets/demo_closeup_iso.mp4",
            fps=fps,
            frame_count=n_frames,
            width=1920,
            height=1080,
            duration_s=3.0,
        ),
        contact_timestamp_s=1.0,
        contact_zone="lower_body",
        operating_regime="closeup_multimodal_3track",
        track1_contact_score=0.90,
        track2_body_dive=BodyDiveSummary(
            fall_onset_timestamp_s=round(fall_idx / fps, 4),
            contact_to_fall_latency_s=round((fall_idx - contact_idx) / fps, 4),
            temporal_discontinuity_score=0.10,
            ballistic_exaggeration_score=0.14,
            peak_archers_bow_score=0.14,
            contact_clutch_mismatch_score=0.04,
            protective_reflex_deficit_score=0.08,
            pose_coverage_ratio=0.96,
            overall_body_dive_score=0.11,
        ),
        track3_facial_score=0.18,
        gate_open_ratio=round(72 / n_frames, 4),
        fused_simulation_risk_score=0.19,
        congruence_label="Consistent Contact + Natural Fall Reflex + Effort-Adjusted Pain Spike",
        explanation_flags=[
            "Facial Quality Gate OPEN (80% coverage, 72 contiguous open frames)",
            "Immediate fall reaction (+0.07s) with protective arm extension",
            "Spatially congruent clutching (lower_body contact -> lower_body clutch)",
            "Sharp effort-adjusted Delta-PSPI spike (+5.4) with low mouth regularity (0.21)",
        ],
        contact_frames=contact_frames,
        body_dive_frames=dive_frames,
        quality_gate_frames=gate_frames,
        facial_pain_frames=pain_frames,
    )


def get_demo_presets() -> dict[str, CaseReport]:
    """Return the two precomputed demo presets for live decision-support walkthroughs."""
    return {
        "Wide-Angle Dive (Facial Gate Closed)": _build_wide_angle_dive_preset(),
        "Close-Up ISO Genuine Pain (Full 3-Track)": _build_closeup_genuine_pain_preset(),
    }


def load_case_report(path: str | Path) -> CaseReport:
    """Load and validate a CaseReport JSON artifact from disk."""
    return CaseReport.from_json_file(path)
