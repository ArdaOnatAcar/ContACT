"""Unit and smoke tests for Track 2 (src/body_dive.py)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from src.body_dive import (
    LEFT_ANKLE,
    LEFT_EAR,
    LEFT_HIP,
    LEFT_KNEE,
    LEFT_SHOULDER,
    LEFT_WRIST,
    NOSE,
    RIGHT_ANKLE,
    RIGHT_EAR,
    RIGHT_HIP,
    RIGHT_KNEE,
    RIGHT_SHOULDER,
    RIGHT_WRIST,
    analyze_pose_sequence,
    compute_angle_3d,
    remap_landmarks_to_fullframe,
    run_body_dive_track,
)
from src.schemas import MEDIAPIPE_POSE_LANDMARK_COUNT, FrameContact


def _make_base_world_landmarks(visibility: float = 0.9) -> np.ndarray:
    """Create a neutral upright standing skeleton in hip-centered meters (+y down)."""
    lm = np.zeros((MEDIAPIPE_POSE_LANDMARK_COUNT, 4), dtype=np.float64)
    lm[:, 3] = visibility
    lm[LEFT_HIP, :3] = [-0.10, 0.0, 0.0]
    lm[RIGHT_HIP, :3] = [0.10, 0.0, 0.0]
    lm[LEFT_SHOULDER, :3] = [-0.18, -0.45, 0.0]
    lm[RIGHT_SHOULDER, :3] = [0.18, -0.45, 0.0]
    lm[NOSE, :3] = [0.0, -0.68, -0.05]
    lm[LEFT_EAR, :3] = [-0.08, -0.66, 0.0]
    lm[RIGHT_EAR, :3] = [0.08, -0.66, 0.0]
    # Arms hanging down protectively
    lm[LEFT_WRIST, :3] = [-0.22, -0.05, -0.10]
    lm[RIGHT_WRIST, :3] = [0.22, -0.05, -0.10]
    # Straight legs
    lm[LEFT_KNEE, :3] = [-0.10, 0.42, 0.0]
    lm[RIGHT_KNEE, :3] = [0.10, 0.42, 0.0]
    lm[LEFT_ANKLE, :3] = [-0.10, 0.84, 0.0]
    lm[RIGHT_ANKLE, :3] = [0.10, 0.84, 0.0]
    return lm


def _make_2d_with_hip(hip_x: float, hip_y: float, vis: float = 0.9) -> list[tuple[float, float, float]]:
    pts = [(hip_x, hip_y, vis)] * MEDIAPIPE_POSE_LANDMARK_COUNT
    pts[LEFT_HIP] = (hip_x - 0.02, hip_y, vis)
    pts[RIGHT_HIP] = (hip_x + 0.02, hip_y, vis)
    return pts


def _build_dive_sequence(num_frames: int = 45, fps: float = 30.0) -> tuple[list[np.ndarray], list[list[tuple[float, float, float]]]]:
    """Simulated dive: contact at 0.5s (f15), delayed collapse at ~0.95s (f28), Archer's Bow + face clutch."""
    wseq = []
    lseq = []
    for idx in range(num_frames):
        w = _make_base_world_landmarks(visibility=0.92)
        hip_y = 0.50
        hip_x = 0.50
        if 17 <= idx < 27:
            # Unnatural upward airborne hop before dropping
            hip_y = 0.50 - 0.06 * np.sin((idx - 17) / 10.0 * np.pi)
            hip_x = 0.50 + 0.015 * (idx - 17)
        if idx >= 20:
            # Archer's Bow: head arched strongly back, torso leaning back, arms raised above shoulders, knees flexed < 100 deg
            w[NOSE, :3] = [0.0, -0.58, 0.22]
            w[LEFT_EAR, :3] = [-0.08, -0.57, 0.20]
            w[RIGHT_EAR, :3] = [0.08, -0.57, 0.20]
            w[LEFT_SHOULDER, :3] = [-0.18, -0.42, 0.14]
            w[RIGHT_SHOULDER, :3] = [0.18, -0.42, 0.14]
            # Wrists raised high and clutching near head/face (contradicting lower_body contact)
            w[LEFT_WRIST, :3] = [-0.09, -0.58, 0.18]
            w[RIGHT_WRIST, :3] = [0.09, -0.58, 0.18]
            # Bilateral knee flexion (~90 deg) lifting feet backward
            w[LEFT_KNEE, :3] = [-0.10, 0.38, -0.10]
            w[RIGHT_KNEE, :3] = [0.10, 0.38, -0.10]
            w[LEFT_ANKLE, :3] = [-0.10, 0.38, 0.32]
            w[RIGHT_ANKLE, :3] = [0.10, 0.38, 0.32]
        if idx >= 28:
            # Delayed collapse at ~0.93s (+0.43s after 0.5s contact)
            hip_y = 0.50 + 0.025 * (idx - 28)
            hip_x = 0.65 + 0.005 * (idx - 28)
        wseq.append(w)
        lseq.append(_make_2d_with_hip(hip_x, hip_y, vis=0.92))
    return wseq, lseq


def _build_natural_stumble_sequence(num_frames: int = 45) -> tuple[list[np.ndarray], list[list[tuple[float, float, float]]]]:
    """Natural protective fall: immediate drop at ~0.56s (f17), arms down, no bow, no face clutch."""
    wseq = []
    lseq = []
    for idx in range(num_frames):
        w = _make_base_world_landmarks(visibility=0.92)
        hip_y = 0.50
        hip_x = 0.50
        if idx >= 17:
            # Immediate downward drop (+0.067s latency)
            hip_y = 0.50 + 0.022 * (idx - 17)
            hip_x = 0.50 + 0.004 * (idx - 17)
            # Arms reach downward protectively toward turf
            w[LEFT_WRIST, :3] = [-0.24, 0.15, -0.22]
            w[RIGHT_WRIST, :3] = [0.24, 0.15, -0.22]
        wseq.append(w)
        lseq.append(_make_2d_with_hip(hip_x, hip_y, vis=0.92))
    return wseq, lseq


def test_compute_angle_3d() -> None:
    assert compute_angle_3d(np.array([1, 0, 0]), np.array([0, 0, 0]), np.array([0, 1, 0])) == pytest.approx(90.0)
    assert compute_angle_3d(np.array([1, 0, 0]), np.array([0, 0, 0]), np.array([-1, 0, 0])) == pytest.approx(180.0)


def test_remap_landmarks_to_fullframe() -> None:
    remapped = remap_landmarks_to_fullframe(
        [(0.5, 0.5, 0.8), (0.0, 1.0, 0.9)],
        crop_bbox_xyxy=(100.0, 50.0, 200.0, 150.0),
        frame_w=400,
        frame_h=200,
    )
    assert remapped[0] == pytest.approx((150.0 / 400.0, 100.0 / 200.0, 0.8))
    assert remapped[1] == pytest.approx((100.0 / 400.0, 150.0 / 200.0, 0.9))


def test_dive_scores_significantly_higher_than_natural_stumble() -> None:
    contact_frames = [
        FrameContact(
            frame_idx=i,
            timestamp_s=round(i / 30.0, 6),
            min_pair_distance_norm=0.2,
            pair_iou=0.1,
            closing_velocity_norm=0.25,  # weak closing speed -> exaggerates hop
            contact_score=0.85 if i == 15 else 0.1,
            estimated_contact_zone="lower_body",
        )
        for i in range(45)
    ]
    dive_w, dive_2d = _build_dive_sequence(45)
    nat_w, nat_2d = _build_natural_stumble_sequence(45)

    _, dive_sum = analyze_pose_sequence(dive_w, dive_2d, contact_frames, 0.5, 30.0)
    _, nat_sum = analyze_pose_sequence(nat_w, nat_2d, contact_frames, 0.5, 30.0)

    assert dive_sum.peak_archers_bow_score > nat_sum.peak_archers_bow_score + 0.45
    assert dive_sum.temporal_discontinuity_score > nat_sum.temporal_discontinuity_score + 0.35
    assert dive_sum.contact_clutch_mismatch_score > nat_sum.contact_clutch_mismatch_score + 0.45
    assert dive_sum.protective_reflex_deficit_score > nat_sum.protective_reflex_deficit_score + 0.50
    assert dive_sum.overall_body_dive_score > nat_sum.overall_body_dive_score + 0.40


def test_low_visibility_frames_are_gated(mock_contact_frames: list[FrameContact]) -> None:
    wseq = [_make_base_world_landmarks(visibility=0.30 if i < 15 else 0.90) for i in range(30)]
    lseq = [_make_2d_with_hip(0.5, 0.5, vis=0.30 if i < 15 else 0.90) for i in range(30)]
    frames, summary = analyze_pose_sequence(wseq, lseq, mock_contact_frames, 0.5, 30.0)
    assert len(frames) == 30
    assert summary.pose_coverage_ratio == pytest.approx(0.5)
    assert all(f.pose_visibility < 0.5 for f in frames[:15])


def test_run_body_dive_track_smoke(
    synthetic_video_path: Path, mock_contact_frames: list[FrameContact]
) -> None:
    frames, summary = run_body_dive_track(
        str(synthetic_video_path),
        mock_contact_frames,
        contact_timestamp_s=0.5,
        pose_model_path="assets/models/pose_landmarker_lite.task",
    )
    assert len(frames) == 30
    assert 0.0 <= summary.overall_body_dive_score <= 1.0
    assert 0.0 <= summary.pose_coverage_ratio <= 1.0
