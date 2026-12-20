"""Unit and smoke tests for Track 3 (src/quality_gate.py & src/face_pain.py)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src.face_pain import (
    MediaPipeProxyAUBackend,
    _select_face_crop_box,
    apply_effort_baseline_normalization,
    compute_mouth_regularity_index,
    compute_pspi,
    remap_face_landmarks_to_fullframe,
    run_facial_pain_track,
)
from src.quality_gate import evaluate_frame_quality_gate, extract_euler_angles_deg
from src.schemas import DEFAULT_AU_BACKEND, FrameContact, FrameFacialPain, FrameQualityGate


def _rotation_matrix_4x4(yaw_deg: float = 0.0, pitch_deg: float = 0.0, roll_deg: float = 0.0) -> np.ndarray:
    y, p, r = np.radians(yaw_deg), np.radians(pitch_deg), np.radians(roll_deg)
    ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    rz = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
    mat = np.eye(4, dtype=np.float64)
    mat[:3, :3] = ry @ rx @ rz
    return mat


def _sharp_frame(h: int = 240, w: int = 320) -> np.ndarray:
    img = np.zeros((h, w, 3), dtype=np.uint8)
    # High-frequency checkerboard pattern for high Laplacian blur variance
    img[::4, ::4] = 255
    img[2::4, 2::4] = 255
    return img


def _face_landmarks_with_height(y_top: float, y_bot: float) -> list[SimpleNamespace]:
    return [
        SimpleNamespace(x=0.4, y=y_top, z=0.0),
        SimpleNamespace(x=0.6, y=y_bot, z=0.0),
    ]


def test_extract_euler_angles_deg() -> None:
    y, p, r = extract_euler_angles_deg(_rotation_matrix_4x4(0.0, 0.0, 0.0))
    assert (y, p, r) == pytest.approx((0.0, 0.0, 0.0), abs=1e-4)

    y, _, _ = extract_euler_angles_deg(_rotation_matrix_4x4(yaw_deg=30.0))
    assert y == pytest.approx(30.0, abs=1e-3)

    _, _, r = extract_euler_angles_deg(_rotation_matrix_4x4(roll_deg=-20.0))
    assert r == pytest.approx(-20.0, abs=1e-3)


def test_quality_gate_rejections_and_open() -> None:
    sharp = _sharp_frame()
    blurry = np.full((240, 320, 3), 120, dtype=np.uint8)
    identity = _rotation_matrix_4x4()

    # No face
    gf = evaluate_frame_quality_gate(sharp, 0, 0.0, None, None)
    assert gf.gate_open is False
    assert gf.reject_reason == "no_face_detected"

    # Below 60 px
    gf = evaluate_frame_quality_gate(sharp, 1, 0.03, _face_landmarks_with_height(0.1, 0.30), identity)
    assert gf.gate_open is False
    assert gf.reject_reason == "face_height_below_60px_gate_closed"

    # 60-100 px warn -> STILL GATE CLOSED
    gf = evaluate_frame_quality_gate(sharp, 2, 0.06, _face_landmarks_with_height(0.1, 0.45), identity)
    assert gf.gate_open is False
    assert gf.reject_reason == "face_height_warn_60_to_100px_gate_closed"

    # Excessive yaw (> 25 deg)
    gf = evaluate_frame_quality_gate(
        sharp, 3, 0.1, _face_landmarks_with_height(0.1, 0.7), _rotation_matrix_4x4(yaw_deg=32.0)
    )
    assert gf.gate_open is False
    assert gf.reject_reason == "excessive_yaw"

    # Excessive roll (> 15 deg)
    gf = evaluate_frame_quality_gate(
        sharp, 4, 0.13, _face_landmarks_with_height(0.1, 0.7), _rotation_matrix_4x4(roll_deg=22.0)
    )
    assert gf.gate_open is False
    assert gf.reject_reason == "excessive_roll"

    # Motion blur
    gf = evaluate_frame_quality_gate(blurry, 5, 0.16, _face_landmarks_with_height(0.1, 0.7), identity)
    assert gf.gate_open is False
    assert gf.reject_reason == "motion_blur"

    # Valid open frame
    gf = evaluate_frame_quality_gate(sharp, 6, 0.2, _face_landmarks_with_height(0.1, 0.7), identity)
    assert gf.gate_open is True
    assert gf.reject_reason is None


def test_mediapipe_proxy_pspi_and_dead_blendshape_exclusion() -> None:
    backend = MediaPipeProxyAUBackend()
    base_bs = {
        "browDownLeft": 0.4,
        "browDownRight": 0.4,
        "cheekSquintLeft": 0.6,
        "cheekSquintRight": 0.6,
        "eyeSquintLeft": 0.2,
        "eyeSquintRight": 0.2,
        "noseSneerLeft": 0.5,
        "noseSneerRight": 0.5,
        "mouthUpperUpLeft": 0.1,
        "mouthUpperUpRight": 0.1,
        "eyeBlinkLeft": 0.2,
        "eyeBlinkRight": 0.2,
    }
    aus_base = backend.extract_aus(None, blendshapes=base_bs)
    pspi_base = compute_pspi(aus_base)
    # 0.4*5 + max(0.6*5, 0.2*5) + max(0.5*5, 0.1*5) + 0.2*5 = 2.0 + 3.0 + 2.5 + 1.0 = 8.5
    assert pspi_base == pytest.approx(8.5)

    # Adding dead blendshapes must NOT alter PSPI
    polluted_bs = dict(base_bs)
    polluted_bs.update({"cheekPuff": 1.0, "tongueOut": 1.0, "jawForward": 1.0, "jawRight": 1.0})
    aus_polluted = backend.extract_aus(None, blendshapes=polluted_bs)
    assert compute_pspi(aus_polluted) == pytest.approx(pspi_base)


def test_effort_baseline_normalization() -> None:
    gates = [
        FrameQualityGate(
            frame_idx=i,
            timestamp_s=round(i / 10.0, 2),
            face_height_px=150.0,
            blur_score=100.0,
            gate_open=True,
        )
        for i in range(6)
    ]
    pains = [
        FrameFacialPain(
            frame_idx=i,
            timestamp_s=round(i / 10.0, 2),
            au_backend=DEFAULT_AU_BACKEND,
            pspi_raw=3.0 if i < 3 else 7.5,
        )
        for i in range(6)
    ]
    normed = apply_effort_baseline_normalization(pains, gates, contact_timestamp_s=0.3)
    assert normed[0].pspi_effort_adjusted == pytest.approx(0.0)
    assert normed[4].pspi_effort_adjusted == pytest.approx(4.5)


def test_mouth_regularity_index() -> None:
    # Too short (< 10 frames) returns None
    assert compute_mouth_regularity_index([0.2] * 5) is None

    regular = [0.35 + 0.005 * i for i in range(15)]
    irregular = [0.15, 0.55, 0.20, 0.62, 0.18, 0.58, 0.25, 0.60, 0.12, 0.50, 0.30, 0.64, 0.22, 0.52, 0.19]
    reg_score = compute_mouth_regularity_index(regular)
    irreg_score = compute_mouth_regularity_index(irregular)
    assert reg_score is not None and irreg_score is not None
    assert reg_score > irreg_score + 0.45


def test_select_face_crop_box_and_remap(mock_contact_frames: list[FrameContact]) -> None:
    box = _select_face_crop_box(15, 320, 240, mock_contact_frames)
    assert box != (0, 0, 320, 240)
    assert 0 <= box[0] < box[2] <= 320
    assert 0 <= box[1] < box[3] <= 240

    # Fallback when contact_frames is None or missing ROI
    assert _select_face_crop_box(0, 320, 240, None) == (0, 0, 320, 240)
    assert _select_face_crop_box(999, 320, 240, mock_contact_frames) == (0, 0, 320, 240)

    # Landmark remapping back to full-frame normalized coords
    lms = [SimpleNamespace(x=0.5, y=0.5, z=0.0)]
    remapped = remap_face_landmarks_to_fullframe(lms, (100, 50, 200, 150), 400, 200)
    assert remapped[0] == pytest.approx((150.0 / 400.0, 100.0 / 200.0))


def test_run_facial_pain_track_smoke_with_roi_lock(
    synthetic_video_path: Path, mock_contact_frames: list[FrameContact]
) -> None:
    gate_frames, pain_frames, track3_score, open_ratio = run_facial_pain_track(
        str(synthetic_video_path),
        contact_timestamp_s=0.5,
        contact_frames=mock_contact_frames,
    )
    assert len(gate_frames) == 30
    assert len(pain_frames) == 30
    # Synthetic stick figures have no real face -> gate closed across clip
    assert open_ratio == pytest.approx(0.0)
    assert track3_score is None
