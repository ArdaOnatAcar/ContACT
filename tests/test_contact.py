"""Unit and smoke tests for Track 1 (src/contact_detector.py)."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.contact_detector import (
    SimpleIoUTracker,
    analyze_tracked_detections,
    compute_iou,
    estimate_contact_zone,
    pad_bbox,
    run_contact_track,
)
from src.schemas import FrameContact


def test_compute_iou() -> None:
    assert compute_iou((0, 0, 10, 10), (0, 0, 10, 10)) == pytest.approx(1.0)
    assert compute_iou((0, 0, 10, 10), (20, 20, 30, 30)) == pytest.approx(0.0)
    assert compute_iou((0, 0, 10, 10), (5, 0, 15, 10)) == pytest.approx(50.0 / 150.0)


def test_pad_bbox_clamps_to_frame() -> None:
    padded = pad_bbox((5.0, 10.0, 45.0, 110.0), frame_w=60, frame_h=120, pad_ratio=0.35)
    assert padded[0] == pytest.approx(0.0)
    assert padded[1] == pytest.approx(0.0)
    assert padded[2] == pytest.approx(59.0)
    assert padded[3] == pytest.approx(120.0)


def test_estimate_contact_zone() -> None:
    target = (100.0, 100.0, 140.0, 200.0)  # height = 100
    assert estimate_contact_zone(target, (110.0, 170.0, 150.0, 210.0), 0.15, 0.4) == "lower_body"
    assert estimate_contact_zone(target, (110.0, 130.0, 150.0, 160.0), 0.20, 0.3) == "torso"
    assert estimate_contact_zone(target, (110.0, 90.0, 150.0, 120.0), 0.15, 0.4) == "head_face"
    assert estimate_contact_zone(target, (300.0, 100.0, 340.0, 200.0), 0.0, 2.0) == "none"


def test_analyze_tracked_detections_synthetic_collision() -> None:
    tracker = SimpleIoUTracker()
    tracked_per_frame = []
    contact_frame = 15
    for idx in range(30):
        # Player A (target) approaches center then drops slightly after frame 15
        if idx <= contact_frame:
            ax = 80.0 + idx * 4.0
            ay = 80.0
        else:
            # Player A recoils/falls past defender after impact
            ax = 140.0 + (idx - contact_frame) * 3.5
            ay = 80.0 + (idx - contact_frame) * 2.0
        # Player B (defender) approaches from right targeting lower body, then slows/separates
        bx = 220.0 - min(idx, contact_frame) * 5.0 - max(0, idx - contact_frame) * 2.0
        by = 135.0
        dets = [
            ((ax, ay, ax + 36.0, ay + 90.0), 0.95),
            ((bx, by, bx + 34.0, by + 55.0), 0.90),
        ]
        tracked_per_frame.append(tracker.update(idx, dets))

    frames, contact_ts, zone = analyze_tracked_detections(
        tracked_per_frame, fps=30.0, frame_w=320, frame_h=240, roi_pad_ratio=0.35
    )
    assert len(frames) == 30
    assert all(isinstance(fc, FrameContact) for fc in frames)
    assert 0.35 <= contact_ts <= 0.70
    assert zone == "lower_body"

    # Closing velocity should be positive before impact
    pre_vel = sum(fc.closing_velocity_norm for fc in frames[2:12]) / 10.0
    assert pre_vel > 0.0

    # Target ROI should be populated and padded larger than base box
    peak_roi = frames[contact_frame].target_roi
    assert peak_roi is not None
    assert peak_roi.padded_bbox_xyxy[0] <= peak_roi.bbox_xyxy[0]
    assert peak_roi.padded_bbox_xyxy[2] >= peak_roi.bbox_xyxy[2]


def test_fall_aware_pair_and_target_point_selection() -> None:
    tracked_per_frame = []
    for idx in range(25):
        # Two standing bystanders overlapping tightly on the right (tracks 10 & 11)
        bystander_a = (10, (500.0, 100.0, 540.0, 220.0), 0.95)
        bystander_b = (11, (510.0, 100.0, 550.0, 220.0), 0.95)
        # Falling target player (track 20) + defender (track 21) on the left
        if idx < 12:
            fall_box = (120.0 + idx * 3.0, 100.0, 160.0 + idx * 3.0, 220.0)
        else:
            # Horizontal flatten on turf
            fall_box = (156.0, 185.0, 275.0, 230.0)
        def_box = (210.0 - min(idx, 12) * 3.0, 100.0, 250.0 - min(idx, 12) * 3.0, 220.0)
        tracked_per_frame.append([bystander_a, bystander_b, (20, fall_box, 0.90), (21, def_box, 0.90)])

    # Without hint, fall-aware selection picks track 20 (falling player) over standing bystanders
    frames, _, _ = analyze_tracked_detections(tracked_per_frame, fps=30.0, frame_w=640, frame_h=360)
    assert frames[0].target_roi is not None
    assert frames[0].target_roi.track_id == 20

    # With explicit target_point_norm pointing at track 10, it locks onto track 10
    hinted, _, _ = analyze_tracked_detections(
        tracked_per_frame,
        fps=30.0,
        frame_w=640,
        frame_h=360,
        target_point_norm=(520.0 / 640.0, 160.0 / 360.0),
    )
    assert hinted[0].target_roi is not None
    assert hinted[0].target_roi.track_id == 10


def test_foreground_filter_ignores_small_crowd_spectators() -> None:
    tracked_per_frame = []
    for idx in range(20):
        # Two tiny overlapping spectators sitting in background crowd (height = 110)
        crowd_a = (1, (40.0, 60.0, 110.0, 170.0), 0.90)
        crowd_b = (2, (50.0, 65.0, 120.0, 175.0), 0.90)
        # Two large foreground athletes fighting (height = 450)
        fighter_a = (10, (180.0 + idx * 3.0, 120.0, 420.0 + idx * 3.0, 570.0), 0.92)
        fighter_b = (11, (540.0 - idx * 4.0, 130.0, 780.0 - idx * 4.0, 580.0), 0.91)
        tracked_per_frame.append([crowd_a, crowd_b, fighter_a, fighter_b])

    frames, _, _ = analyze_tracked_detections(tracked_per_frame, fps=30.0, frame_w=1170, frame_h=720)
    assert frames[0].target_roi is not None
    assert frames[0].target_roi.track_id in {10, 11}


def test_run_contact_track_smoke_with_yolo(synthetic_video_path: Path) -> None:
    frames, contact_ts, zone = run_contact_track(str(synthetic_video_path))
    assert len(frames) == 30
    assert all(isinstance(fc, FrameContact) for fc in frames)
    assert contact_ts >= 0.0
    assert zone in {"lower_body", "torso", "head_face", "none"}
