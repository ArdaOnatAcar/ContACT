"""Track 3: Facial Optical Quality Gate (in-memory only; never persists face crops)."""

from __future__ import annotations

from typing import Any, Optional, Sequence

import cv2
import numpy as np

from src.schemas import (
    FACIAL_MAX_ABS_ROLL_DEG,
    FACIAL_MAX_ABS_YAW_DEG,
    FACIAL_MIN_HEIGHT_PX,
    FACIAL_WARN_HEIGHT_PX,
    FrameQualityGate,
)


def extract_euler_angles_deg(transformation_matrix: np.ndarray) -> tuple[float, float, float]:
    """Extract (yaw_deg, pitch_deg, roll_deg) from a 4x4 facial transformation matrix.

    Uses Tait-Bryan Y-X-Z (yaw around Y, pitch around X, roll around Z) convention:
        R = Ry(yaw) @ Rx(pitch) @ Rz(roll)
    """
    mat = np.asarray(transformation_matrix, dtype=np.float64)
    if mat.shape != (4, 4):
        raise ValueError(f"Expected 4x4 transformation matrix, got {mat.shape}")
    r = mat[:3, :3]
    sin_pitch = float(np.clip(-r[1, 2], -1.0, 1.0))
    pitch = float(np.arcsin(sin_pitch))
    cos_pitch = float(np.cos(pitch))

    if abs(cos_pitch) > 1e-6:
        yaw = float(np.arctan2(r[0, 2], r[2, 2]))
        roll = float(np.arctan2(r[1, 0], r[1, 1]))
    else:
        # Gimbal lock fallback
        yaw = float(np.arctan2(-r[2, 0], r[0, 0]))
        roll = 0.0

    return (
        float(np.degrees(yaw)),
        float(np.degrees(pitch)),
        float(np.degrees(roll)),
    )


def compute_face_bbox_px(
    face_landmarks: Sequence[Any], frame_w: int, frame_h: int
) -> tuple[int, int, int, int]:
    """Compute pixel-space bounding box (x1, y1, x2, y2) around detected face landmarks."""
    xs = [float(lm.x) * frame_w for lm in face_landmarks]
    ys = [float(lm.y) * frame_h for lm in face_landmarks]
    x1 = max(0, min(frame_w - 1, int(np.floor(min(xs)))))
    y1 = max(0, min(frame_h - 1, int(np.floor(min(ys)))))
    x2 = max(x1 + 1, min(frame_w, int(np.ceil(max(xs)))))
    y2 = max(y1 + 1, min(frame_h, int(np.ceil(max(ys)))))
    return (x1, y1, x2, y2)


def compute_laplacian_blur(
    frame_bgr: np.ndarray,
    face_bbox_xyxy: Optional[tuple[int, int, int, int]] = None,
) -> float:
    """Compute Laplacian variance blur score (in-memory only, never saved to disk)."""
    if frame_bgr is None or frame_bgr.size == 0:
        return 0.0
    roi = frame_bgr
    if face_bbox_xyxy is not None:
        fh, fw = frame_bgr.shape[:2]
        x1, y1, x2, y2 = face_bbox_xyxy
        x1 = max(0, min(fw - 1, int(x1)))
        y1 = max(0, min(fh - 1, int(y1)))
        x2 = max(x1 + 1, min(fw, int(x2)))
        y2 = max(y1 + 1, min(fh, int(y2)))
        roi = frame_bgr[y1:y2, x1:x2]
    if roi.size == 0:
        return 0.0
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if roi.ndim == 3 else roi
    return float(max(0.0, cv2.Laplacian(gray, cv2.CV_64F).var()))


def evaluate_frame_quality_gate(
    frame_bgr: np.ndarray,
    frame_idx: int,
    timestamp_s: float,
    face_landmarks: Optional[Sequence[Any]],
    transformation_matrix: Optional[np.ndarray],
    min_face_height_px: float = FACIAL_MIN_HEIGHT_PX,
    max_abs_yaw_deg: float = FACIAL_MAX_ABS_YAW_DEG,
    max_abs_roll_deg: float = FACIAL_MAX_ABS_ROLL_DEG,
    min_blur_score: float = 15.0,
) -> FrameQualityGate:
    """Evaluate strict Track 3 Facial Optical Quality Gate for a single frame."""
    if not face_landmarks:
        return FrameQualityGate(
            frame_idx=frame_idx,
            timestamp_s=round(max(0.0, timestamp_s), 6),
            face_height_px=0.0,
            yaw_deg=None,
            pitch_deg=None,
            roll_deg=None,
            blur_score=0.0,
            gate_open=False,
            reject_reason="no_face_detected",
        )

    fh, fw = frame_bgr.shape[:2]
    bbox = compute_face_bbox_px(face_landmarks, fw, fh)
    face_height_px = float(max(0, bbox[3] - bbox[1]))
    blur_score = compute_laplacian_blur(frame_bgr, bbox)

    yaw_deg: Optional[float] = None
    pitch_deg: Optional[float] = None
    roll_deg: Optional[float] = None
    if transformation_matrix is not None:
        yaw_deg, pitch_deg, roll_deg = extract_euler_angles_deg(transformation_matrix)

    # Strict gate checks in order of optical severity
    if face_height_px < min_face_height_px:
        if face_height_px >= FACIAL_WARN_HEIGHT_PX:
            reason = "face_height_warn_60_to_100px_gate_closed"
        else:
            reason = "face_height_below_60px_gate_closed"
        return FrameQualityGate(
            frame_idx=frame_idx,
            timestamp_s=round(max(0.0, timestamp_s), 6),
            face_height_px=round(face_height_px, 2),
            yaw_deg=round(yaw_deg, 2) if yaw_deg is not None else None,
            pitch_deg=round(pitch_deg, 2) if pitch_deg is not None else None,
            roll_deg=round(roll_deg, 2) if roll_deg is not None else None,
            blur_score=round(blur_score, 2),
            gate_open=False,
            reject_reason=reason,
        )

    if yaw_deg is not None and abs(yaw_deg) > max_abs_yaw_deg:
        return FrameQualityGate(
            frame_idx=frame_idx,
            timestamp_s=round(max(0.0, timestamp_s), 6),
            face_height_px=round(face_height_px, 2),
            yaw_deg=round(yaw_deg, 2),
            pitch_deg=round(pitch_deg, 2) if pitch_deg is not None else None,
            roll_deg=round(roll_deg, 2) if roll_deg is not None else None,
            blur_score=round(blur_score, 2),
            gate_open=False,
            reject_reason="excessive_yaw",
        )

    if roll_deg is not None and abs(roll_deg) > max_abs_roll_deg:
        return FrameQualityGate(
            frame_idx=frame_idx,
            timestamp_s=round(max(0.0, timestamp_s), 6),
            face_height_px=round(face_height_px, 2),
            yaw_deg=round(yaw_deg, 2) if yaw_deg is not None else None,
            pitch_deg=round(pitch_deg, 2) if pitch_deg is not None else None,
            roll_deg=round(roll_deg, 2),
            blur_score=round(blur_score, 2),
            gate_open=False,
            reject_reason="excessive_roll",
        )

    if blur_score < min_blur_score:
        return FrameQualityGate(
            frame_idx=frame_idx,
            timestamp_s=round(max(0.0, timestamp_s), 6),
            face_height_px=round(face_height_px, 2),
            yaw_deg=round(yaw_deg, 2) if yaw_deg is not None else None,
            pitch_deg=round(pitch_deg, 2) if pitch_deg is not None else None,
            roll_deg=round(roll_deg, 2) if roll_deg is not None else None,
            blur_score=round(blur_score, 2),
            gate_open=False,
            reject_reason="motion_blur",
        )

    return FrameQualityGate(
        frame_idx=frame_idx,
        timestamp_s=round(max(0.0, timestamp_s), 6),
        face_height_px=round(face_height_px, 2),
        yaw_deg=round(yaw_deg, 2) if yaw_deg is not None else None,
        pitch_deg=round(pitch_deg, 2) if pitch_deg is not None else None,
        roll_deg=round(roll_deg, 2) if roll_deg is not None else None,
        blur_score=round(blur_score, 2),
        gate_open=True,
        reject_reason=None,
    )
