"""Deterministic synthetic fixtures for isolated Phase 2 worker smoke tests."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from src.schemas import (
    DEFAULT_AU_BACKEND,
    BodyDiveSummary,
    CaseReport,
    ClipMetadata,
    ContactZone,
    FrameBodyDive,
    FrameContact,
    FrameFacialPain,
    FrameQualityGate,
    PlayerROI,
)


def _clamp_box(
    x1: float, y1: float, x2: float, y2: float, width: int, height: int
) -> tuple[float, float, float, float]:
    return (
        max(0.0, min(float(width), x1)),
        max(0.0, min(float(height), y1)),
        max(0.0, min(float(width), x2)),
        max(0.0, min(float(height), y2)),
    )


def generate_synthetic_video(
    output_path: Path,
    fps: float = 30.0,
    duration_s: float = 1.0,
    width: int = 320,
    height: int = 240,
) -> Path:
    """Create a deterministic synthetic football clip (2 figures approaching & colliding)."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame_count = max(1, int(round(fps * duration_s)))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
    if not writer.isOpened():
        raise RuntimeError(f"cv2.VideoWriter failed to open {output_path} with mp4v codec.")

    try:
        mid_frame = frame_count // 2
        for idx in range(frame_count):
            # Green pitch with simple white touchline/midline
            frame = np.full((height, width, 3), (45, 130, 50), dtype=np.uint8)
            cv2.line(frame, (0, height // 2), (width, height // 2), (235, 235, 235), 2)
            cv2.line(frame, (width // 2, 0), (width // 2, height), (235, 235, 235), 2)

            # Player A (target, blue/white) moves right to center then drops downward after contact
            if idx <= mid_frame:
                ax = int(width * 0.25 + (idx / max(1, mid_frame)) * (width * 0.22))
                ay = int(height * 0.55)
            else:
                post_t = (idx - mid_frame) / max(1, frame_count - mid_frame)
                ax = int(width * 0.47 + post_t * (width * 0.08))
                ay = int(height * 0.55 + post_t * (height * 0.14))

            # Player B (defender, red) approaches from right to center
            bx = int(width * 0.78 - min(1.0, idx / max(1, mid_frame)) * (width * 0.26))
            by = int(height * 0.55)

            # Draw Player A stick/torso figure
            cv2.rectangle(frame, (ax - 10, ay - 28), (ax + 10, ay + 12), (220, 120, 40), -1)
            cv2.circle(frame, (ax, ay - 36), 8, (220, 200, 180), -1)
            cv2.line(frame, (ax - 5, ay + 12), (ax - 7, ay + 36), (240, 240, 240), 4)
            cv2.line(frame, (ax + 5, ay + 12), (ax + 7, ay + 36), (240, 240, 240), 4)

            # Draw Player B stick/torso figure
            cv2.rectangle(frame, (bx - 10, by - 28), (bx + 10, by + 12), (40, 40, 210), -1)
            cv2.circle(frame, (bx, by - 36), 8, (215, 195, 175), -1)
            cv2.line(frame, (bx - 5, by + 12), (bx - 7, by + 36), (240, 240, 240), 4)
            cv2.line(frame, (bx + 5, by + 12), (bx + 7, by + 36), (240, 240, 240), 4)

            writer.write(frame)
    finally:
        writer.release()

    return output_path


def build_mock_contact_frames(
    num_frames: int = 30,
    fps: float = 30.0,
    contact_frame: int = 15,
    contact_zone: ContactZone = "lower_body",
    width: int = 320,
    height: int = 240,
) -> list[FrameContact]:
    """Build deterministic FrameContact sequence peaking at contact_frame."""
    frames: list[FrameContact] = []
    for idx in range(num_frames):
        dist_from_peak = abs(idx - contact_frame)
        contact_score = float(np.exp(-0.5 * (dist_from_peak / 2.2) ** 2))
        pair_iou = float(max(0.0, 0.35 - dist_from_peak * 0.06))
        min_pair_distance_norm = float(0.04 + dist_from_peak * 0.025)
        closing_velocity_norm = float(0.85 if idx < contact_frame else -0.15)
        zone: ContactZone = contact_zone if dist_from_peak <= 3 else "none"

        cx = width * (0.45 + 0.003 * idx)
        cy = height * (0.55 + (0.005 * (idx - contact_frame) if idx > contact_frame else 0.0))
        bw, bh = 36.0, 88.0
        bbox = _clamp_box(cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2, width, height)
        pad_x, pad_y = bw * 0.35, bh * 0.35
        padded = _clamp_box(
            bbox[0] - pad_x,
            bbox[1] - pad_y,
            bbox[2] + pad_x,
            bbox[3] + pad_y,
            width,
            height,
        )

        roi = PlayerROI(
            frame_idx=idx,
            bbox_xyxy=bbox,
            padded_bbox_xyxy=padded,
            track_id=1,
            confidence=0.92,
        )
        frames.append(
            FrameContact(
                frame_idx=idx,
                timestamp_s=round(idx / fps, 6),
                min_pair_distance_norm=round(min_pair_distance_norm, 6),
                pair_iou=round(pair_iou, 6),
                closing_velocity_norm=round(closing_velocity_norm, 6),
                contact_score=round(contact_score, 6),
                estimated_contact_zone=zone,
                target_roi=roi,
            )
        )
    return frames


@pytest.fixture
def synthetic_video_path(tmp_path: Path) -> Path:
    """Path to a generated 1-second 30 fps synthetic football MP4."""
    return generate_synthetic_video(tmp_path / "synthetic_clip.mp4")


@pytest.fixture
def mock_contact_frames() -> list[FrameContact]:
    """Deterministic 30-frame mock Track 1 contact sequence peaking at frame 15 (0.5s)."""
    return build_mock_contact_frames()


@pytest.fixture
def sample_wide_angle_report(
    synthetic_video_path: Path, mock_contact_frames: list[FrameContact]
) -> CaseReport:
    """Sample CaseReport in wide_angle_biomech_only regime (Facial Gate CLOSED)."""
    meta = ClipMetadata(
        video_path=str(synthetic_video_path),
        fps=30.0,
        frame_count=30,
        width=320,
        height=240,
        duration_s=1.0,
    )
    summary = BodyDiveSummary(
        fall_onset_timestamp_s=0.9,
        contact_to_fall_latency_s=0.4,
        temporal_discontinuity_score=0.72,
        ballistic_exaggeration_score=0.65,
        peak_archers_bow_score=0.81,
        contact_clutch_mismatch_score=0.88,
        protective_reflex_deficit_score=0.75,
        pose_coverage_ratio=0.90,
        overall_body_dive_score=0.78,
    )
    gate_frames = [
        FrameQualityGate(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 6),
            face_height_px=28.0,
            yaw_deg=18.0,
            pitch_deg=4.0,
            roll_deg=3.0,
            blur_score=65.0,
            gate_open=False,
            reject_reason="face_height_below_100px",
        )
        for i in range(30)
    ]
    dive_frames = [
        FrameBodyDive(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 6),
            pose_visibility=0.88,
            archers_bow_score=0.81 if i >= 18 else 0.15,
            torso_arch_deg=34.0 if i >= 18 else 6.0,
            arms_raised_nonprotective=(i >= 18),
            bilateral_knee_flex_deg=105.0 if i >= 18 else 165.0,
            hip_vertical_vel=0.45 if i >= 18 else 0.0,
            clutched_zone="head_face" if i >= 20 else "none",
            contact_clutch_mismatch=(i >= 20),
            frame_dive_cue_score=0.78 if i >= 18 else 0.12,
            landmarks_2d_fullframe=[(0.5, 0.5, 0.9)] * 33,
        )
        for i in range(30)
    ]
    return CaseReport(
        clip_metadata=meta,
        contact_timestamp_s=0.5,
        contact_zone="lower_body",
        operating_regime="wide_angle_biomech_only",
        track1_contact_score=0.85,
        track2_body_dive=summary,
        track3_facial_score=None,
        gate_open_ratio=0.0,
        fused_simulation_risk_score=0.74,
        congruence_label="Review Prompt: Elevated Body-Language Anomaly (Facial Gate Closed)",
        explanation_flags=[
            "Facial Track Disabled — Optical Quality Gate Closed; relying on Contact + Body-Language Dive",
            "High Archer's Bow + Contact-Clutch Mismatch (lower_body -> head_face)",
        ],
        contact_frames=mock_contact_frames,
        body_dive_frames=dive_frames,
        quality_gate_frames=gate_frames,
        facial_pain_frames=[],
    )


@pytest.fixture
def sample_closeup_report(
    synthetic_video_path: Path, mock_contact_frames: list[FrameContact]
) -> CaseReport:
    """Sample CaseReport in closeup_multimodal_3track regime (Facial Gate OPEN)."""
    meta = ClipMetadata(
        video_path=str(synthetic_video_path),
        fps=30.0,
        frame_count=30,
        width=320,
        height=240,
        duration_s=1.0,
    )
    summary = BodyDiveSummary(
        fall_onset_timestamp_s=0.56,
        contact_to_fall_latency_s=0.06,
        temporal_discontinuity_score=0.12,
        ballistic_exaggeration_score=0.18,
        peak_archers_bow_score=0.15,
        contact_clutch_mismatch_score=0.05,
        protective_reflex_deficit_score=0.10,
        pose_coverage_ratio=0.95,
        overall_body_dive_score=0.13,
    )
    gate_frames = [
        FrameQualityGate(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 6),
            face_height_px=156.0,
            yaw_deg=6.0,
            pitch_deg=3.0,
            roll_deg=2.0,
            blur_score=180.0,
            gate_open=True,
            reject_reason=None,
        )
        for i in range(30)
    ]
    pain_frames = [
        FrameFacialPain(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 6),
            au_backend=DEFAULT_AU_BACKEND,
            pspi_raw=1.2 if i < 15 else 6.4,
            pspi_effort_adjusted=0.0 if i < 15 else 5.2,
            mouth_open_mar=0.18 if i < 15 else 0.52,
            mouth_regularity_index=0.22,
        )
        for i in range(30)
    ]
    return CaseReport(
        clip_metadata=meta,
        contact_timestamp_s=0.5,
        contact_zone="lower_body",
        operating_regime="closeup_multimodal_3track",
        track1_contact_score=0.88,
        track2_body_dive=summary,
        track3_facial_score=0.18,
        gate_open_ratio=1.0,
        fused_simulation_risk_score=0.21,
        congruence_label="Consistent Contact + Natural Fall Reflex + Effort-Adjusted Pain Spike",
        explanation_flags=[
            "Facial Quality Gate OPEN (100% coverage, >= 10 contiguous frames)",
            "Natural protective fall reflex and congruent post-contact pain dynamics",
        ],
        contact_frames=mock_contact_frames,
        body_dive_frames=[],
        quality_gate_frames=gate_frames,
        facial_pain_frames=pain_frames,
    )
