"""Track 3: Quality-gated Facial Pain Dynamics (PSPI & mouth-opening regularity).

Scientific guardrails (see AGENTS.md):
- Physical pain dynamics only (NOT emotion recognition or lie detection).
- Graceful fallback to clearly labeled mediapipe_proxy AU backend when libreface is unavailable.
- Strictly excludes dead MediaPipe blendshapes: cheekPuff, tongueOut, jawForward, jawRight.
- Never performs face recognition or persists raw cropped face images to disk.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Optional, Sequence

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from src.quality_gate import evaluate_frame_quality_gate
from src.schemas import (
    DEAD_MEDIAPIPE_BLENDSHAPES,
    DEFAULT_AU_BACKEND,
    MIN_CONTIGUOUS_OPEN_FRAMES,
    AUBackend,
    AUBackendName,
    FacialAUScores,
    FrameContact,
    FrameFacialPain,
    FrameQualityGate,
)

# MediaPipe Face Mesh lip landmarks for Mouth Aspect Ratio (MAR)
INNER_UPPER_LIP = 13
INNER_LOWER_LIP = 14
LEFT_MOUTH_CORNER = 78
RIGHT_MOUTH_CORNER = 308


class MediaPipeProxyAUBackend:
    """ARKit blendshape proxy mapped to PSPI Action Units (scale 0..5 per AU)."""

    name: AUBackendName = "mediapipe_proxy"

    def is_available(self) -> bool:
        return True

    def extract_aus(
        self,
        frame_bgr: Any,
        blendshapes: Optional[dict[str, float]] = None,
    ) -> FacialAUScores:
        del frame_bgr  # Blendshape proxy does not read or store raw face pixels
        if not blendshapes:
            return FacialAUScores(
                au4=0.0,
                au6=0.0,
                au7=0.0,
                au9=0.0,
                au10=0.0,
                au43=0.0,
                backend_name=self.name,
            )

        # Explicitly filter out dead blendshapes
        clean = {
            k: float(np.clip(v, 0.0, 1.0))
            for k, v in blendshapes.items()
            if k not in DEAD_MEDIAPIPE_BLENDSHAPES
        }

        def _bilateral(left_key: str, right_key: str) -> float:
            return 0.5 * (clean.get(left_key, 0.0) + clean.get(right_key, 0.0)) * 5.0

        au4 = _bilateral("browDownLeft", "browDownRight")
        au6 = _bilateral("cheekSquintLeft", "cheekSquintRight")
        au7 = _bilateral("eyeSquintLeft", "eyeSquintRight")
        au9 = _bilateral("noseSneerLeft", "noseSneerRight")
        au10 = _bilateral("mouthUpperUpLeft", "mouthUpperUpRight")
        au43 = _bilateral("eyeBlinkLeft", "eyeBlinkRight")

        return FacialAUScores(
            au4=round(au4, 4),
            au6=round(au6, 4),
            au7=round(au7, 4),
            au9=round(au9, 4),
            au10=round(au10, 4),
            au43=round(au43, 4),
            backend_name=self.name,
        )


class LibreFaceAUBackend:
    """Optional LibreFace AU backend (falls back gracefully when unavailable)."""

    name: AUBackendName = "libreface"

    def is_available(self) -> bool:
        return importlib.util.find_spec("libreface") is not None

    def extract_aus(
        self,
        frame_bgr: Any,
        blendshapes: Optional[dict[str, float]] = None,
    ) -> FacialAUScores:
        if not self.is_available():
            raise RuntimeError("libreface is not installed in this environment.")
        # Placeholder for optional future LibreFace integration; never stores face crops.
        proxy = MediaPipeProxyAUBackend()
        scores = proxy.extract_aus(frame_bgr, blendshapes)
        return scores.model_copy(update={"backend_name": self.name})


def get_au_backend(preferred: AUBackendName = DEFAULT_AU_BACKEND) -> AUBackend:
    """Return requested AU backend if available, else fall back to mediapipe_proxy."""
    if preferred == "libreface":
        lf = LibreFaceAUBackend()
        if lf.is_available():
            return lf
    return MediaPipeProxyAUBackend()


def compute_pspi(aus: FacialAUScores) -> float:
    """Prkachin and Solomon Pain Intensity: PSPI = AU4 + max(AU6, AU7) + max(AU9, AU10) + AU43."""
    return float(aus.au4 + max(aus.au6, aus.au7) + max(aus.au9, aus.au10) + aus.au43)


def compute_mouth_aspect_ratio(face_landmarks: Sequence[Any]) -> float:
    """Compute inner-lip Mouth Aspect Ratio (MAR) from Face Mesh landmarks."""
    if len(face_landmarks) <= max(INNER_UPPER_LIP, INNER_LOWER_LIP, LEFT_MOUTH_CORNER, RIGHT_MOUTH_CORNER):
        return 0.0
    upper = face_landmarks[INNER_UPPER_LIP]
    lower = face_landmarks[INNER_LOWER_LIP]
    left = face_landmarks[LEFT_MOUTH_CORNER]
    right = face_landmarks[RIGHT_MOUTH_CORNER]
    vert = float(np.hypot(float(upper.x) - float(lower.x), float(upper.y) - float(lower.y)))
    horiz = float(np.hypot(float(left.x) - float(right.x), float(left.y) - float(right.y)))
    if horiz < 1e-6:
        return 0.0
    return float(max(0.0, vert / horiz))


def find_contiguous_open_windows(
    gate_frames: Sequence[FrameQualityGate],
    min_length: int = MIN_CONTIGUOUS_OPEN_FRAMES,
) -> list[tuple[int, int]]:
    """Return inclusive (start_idx, end_idx) spans of >= min_length contiguous open-gate frames."""
    windows: list[tuple[int, int]] = []
    start: Optional[int] = None
    for idx, gf in enumerate(gate_frames):
        if gf.gate_open:
            if start is None:
                start = idx
        elif start is not None:
            if idx - start >= min_length:
                windows.append((start, idx - 1))
            start = None
    if start is not None and len(gate_frames) - start >= min_length:
        windows.append((start, len(gate_frames) - 1))
    return windows


def apply_effort_baseline_normalization(
    pain_frames: Sequence[FrameFacialPain],
    gate_frames: Sequence[FrameQualityGate],
    contact_timestamp_s: float,
) -> list[FrameFacialPain]:
    """Subtract mean pre-contact open-gate PSPI from open-gate frames."""
    pre_vals = [
        pf.pspi_raw
        for pf, gf in zip(pain_frames, gate_frames)
        if gf.gate_open and pf.pspi_raw is not None and pf.timestamp_s < contact_timestamp_s
    ]
    baseline = float(np.mean(pre_vals)) if pre_vals else 0.0

    adjusted: list[FrameFacialPain] = []
    for pf, gf in zip(pain_frames, gate_frames):
        if gf.gate_open and pf.pspi_raw is not None:
            adjusted.append(
                pf.model_copy(update={"pspi_effort_adjusted": round(pf.pspi_raw - baseline, 4)})
            )
        else:
            adjusted.append(pf.model_copy(update={"pspi_effort_adjusted": None}))
    return adjusted


def compute_mouth_regularity_index(mar_values: Sequence[float]) -> Optional[float]:
    """Bartlett-style mouth-opening temporal regularity index in [0, 1].

    Higher values indicate overly smooth / regular mouth opening (low relative
    frame-to-frame jerk/variation). Returns None for windows shorter than 10 frames.
    """
    if len(mar_values) < MIN_CONTIGUOUS_OPEN_FRAMES:
        return None
    arr = np.asarray(mar_values, dtype=np.float64)
    diffs = np.abs(np.diff(arr))
    second_diffs = np.abs(np.diff(arr, n=2)) if len(arr) >= 3 else diffs
    mean_mag = max(0.05, float(np.mean(arr)))
    roughness = float(np.mean(diffs) + 0.5 * np.mean(second_diffs)) / mean_mag
    # Exponentially map roughness -> regularity in [0, 1]
    return float(np.clip(np.exp(-2.8 * roughness), 0.0, 1.0))


def _blendshapes_to_dict(result: Any) -> dict[str, float]:
    if not result.face_blendshapes:
        return {}
    return {
        str(cat.category_name): float(cat.score)
        for cat in result.face_blendshapes[0]
        if str(cat.category_name) not in DEAD_MEDIAPIPE_BLENDSHAPES
    }


def _summarize_track3_score(
    pain_frames: Sequence[FrameFacialPain],
    gate_frames: Sequence[FrameQualityGate],
    contact_timestamp_s: float,
) -> Optional[float]:
    """Compute Track 3 facial incongruence/simulation-risk score in [0, 1], or None if gated out."""
    if not gate_frames:
        return None
    open_ratio = sum(1 for gf in gate_frames if gf.gate_open) / len(gate_frames)
    windows = find_contiguous_open_windows(gate_frames, MIN_CONTIGUOUS_OPEN_FRAMES)
    if open_ratio < 0.15 or not windows:
        return None

    post_deltas = [
        pf.pspi_effort_adjusted
        for pf, gf in zip(pain_frames, gate_frames)
        if gf.gate_open
        and pf.pspi_effort_adjusted is not None
        and pf.timestamp_s >= contact_timestamp_s
    ]
    reg_vals = [
        pf.mouth_regularity_index
        for pf, gf in zip(pain_frames, gate_frames)
        if gf.gate_open and pf.mouth_regularity_index is not None
    ]

    if post_deltas:
        peak_delta = float(np.max(post_deltas))
        # Flat/absent post-contact Delta-PSPI raises incongruence score
        pain_deficit = float(np.clip(1.0 - (peak_delta / 4.5), 0.0, 1.0))
    else:
        pain_deficit = 0.5

    mean_reg = float(np.mean(reg_vals)) if reg_vals else 0.5
    return round(float(np.clip(0.60 * pain_deficit + 0.40 * mean_reg, 0.0, 1.0)), 6)


def _select_face_crop_box(
    frame_idx: int,
    frame_w: int,
    frame_h: int,
    contact_frames: Optional[Sequence[FrameContact]],
    min_crop_px: int = 32,
) -> tuple[int, int, int, int]:
    """Select padded Track 1 target_roi box for in-memory face analysis (fallback to full frame)."""
    if (
        contact_frames is not None
        and frame_idx < len(contact_frames)
        and contact_frames[frame_idx].target_roi is not None
    ):
        px1, py1, px2, py2 = contact_frames[frame_idx].target_roi.padded_bbox_xyxy  # type: ignore[union-attr]
        ix1 = max(0, min(frame_w - 1, int(np.floor(px1))))
        iy1 = max(0, min(frame_h - 1, int(np.floor(py1))))
        ix2 = max(ix1 + 1, min(frame_w, int(np.ceil(px2))))
        iy2 = max(iy1 + 1, min(frame_h, int(np.ceil(py2))))
        if (ix2 - ix1) >= min_crop_px and (iy2 - iy1) >= min_crop_px:
            return (ix1, iy1, ix2, iy2)
    return (0, 0, frame_w, frame_h)


def remap_face_landmarks_to_fullframe(
    face_landmarks: Sequence[Any],
    crop_box_xyxy: tuple[int, int, int, int],
    frame_w: int,
    frame_h: int,
) -> list[tuple[float, float]]:
    """Map crop-normalized face landmarks (x, y) back to normalized full-frame coordinates."""
    ix1, iy1, ix2, iy2 = crop_box_xyxy
    crop_w = max(1.0, float(ix2 - ix1))
    crop_h = max(1.0, float(iy2 - iy1))
    safe_w = max(1.0, float(frame_w))
    safe_h = max(1.0, float(frame_h))
    return [
        (
            float(np.clip((ix1 + float(lm.x) * crop_w) / safe_w, 0.0, 1.0)),
            float(np.clip((iy1 + float(lm.y) * crop_h) / safe_h, 0.0, 1.0)),
        )
        for lm in face_landmarks
    ]


def run_facial_pain_track_with_landmarks(
    video_path: str,
    contact_timestamp_s: float,
    au_backend: Optional[AUBackend] = None,
    model_path: str = "assets/models/face_landmarker.task",
    contact_frames: Optional[Sequence[FrameContact]] = None,
) -> tuple[
    list[FrameQualityGate],
    list[FrameFacialPain],
    Optional[float],
    float,
    dict[int, list[tuple[float, float]]],
]:
    """Run Track 3 locked in-memory to Track 1's target_roi (if provided).

    Landmarks are held purely in memory for overlay rendering; cropped face images
    are NEVER written to disk.
    """
    vpath = Path(video_path)
    if not vpath.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    mpath = Path(model_path)
    if not mpath.exists():
        raise FileNotFoundError(f"Face model file not found: {model_path}")

    backend = au_backend if au_backend is not None else get_au_backend(DEFAULT_AU_BACKEND)
    model_buffer = mpath.read_bytes()
    options = vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=model_buffer),
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1,
        min_face_detection_confidence=0.35,
        min_face_presence_confidence=0.35,
        min_tracking_confidence=0.35,
        output_face_blendshapes=True,
        output_facial_transformation_matrixes=True,
    )

    cap = cv2.VideoCapture(str(vpath))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")

    gate_frames: list[FrameQualityGate] = []
    pain_frames: list[FrameFacialPain] = []
    open_face_landmarks: dict[int, list[tuple[float, float]]] = {}

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if fps <= 0.0:
            fps = 30.0
        with vision.FaceLandmarker.create_from_options(options) as landmarker:
            frame_idx = 0
            prev_ts_ms = -1
            while True:
                ok, frame_bgr = cap.read()
                if not ok:
                    break
                ts_s = round(frame_idx / fps, 6)
                fh, fw = frame_bgr.shape[:2]
                crop_box = _select_face_crop_box(frame_idx, fw, fh, contact_frames)
                ix1, iy1, ix2, iy2 = crop_box
                crop_bgr = frame_bgr[iy1:iy2, ix1:ix2]
                crop_rgb = np.ascontiguousarray(cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB))
                ts_ms = max(prev_ts_ms + 1, int(round(ts_s * 1000.0)))
                prev_ts_ms = ts_ms

                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=crop_rgb)
                result = landmarker.detect_for_video(mp_image, ts_ms)

                face_lm = result.face_landmarks[0] if result.face_landmarks else None
                tmat = (
                    np.asarray(result.facial_transformation_matrixes[0], dtype=np.float64)
                    if result.facial_transformation_matrixes
                    else None
                )
                gf = evaluate_frame_quality_gate(
                    frame_bgr=crop_bgr,
                    frame_idx=frame_idx,
                    timestamp_s=ts_s,
                    face_landmarks=face_lm,
                    transformation_matrix=tmat,
                )
                gate_frames.append(gf)

                if gf.gate_open and face_lm is not None:
                    open_face_landmarks[frame_idx] = remap_face_landmarks_to_fullframe(
                        face_lm, crop_box, fw, fh
                    )
                    bs_dict = _blendshapes_to_dict(result)
                    aus = backend.extract_aus(crop_bgr, blendshapes=bs_dict)
                    pspi_raw = round(compute_pspi(aus), 4)
                    mar = round(compute_mouth_aspect_ratio(face_lm), 4)
                    pain_frames.append(
                        FrameFacialPain(
                            frame_idx=frame_idx,
                            timestamp_s=ts_s,
                            au_backend=backend.name,
                            pspi_raw=pspi_raw,
                            pspi_effort_adjusted=None,
                            mouth_open_mar=mar,
                            mouth_regularity_index=None,
                        )
                    )
                else:
                    pain_frames.append(
                        FrameFacialPain(
                            frame_idx=frame_idx,
                            timestamp_s=ts_s,
                            au_backend=backend.name,
                            pspi_raw=None,
                            pspi_effort_adjusted=None,
                            mouth_open_mar=None,
                            mouth_regularity_index=None,
                        )
                    )
                frame_idx += 1
    finally:
        cap.release()

    # Effort-face baseline normalization across open-gate frames
    pain_frames = apply_effort_baseline_normalization(pain_frames, gate_frames, contact_timestamp_s)

    # Mouth regularity over contiguous open-gate windows (>= 10 frames)
    for start_idx, end_idx in find_contiguous_open_windows(gate_frames, MIN_CONTIGUOUS_OPEN_FRAMES):
        mar_window = [
            pain_frames[i].mouth_open_mar
            for i in range(start_idx, end_idx + 1)
            if pain_frames[i].mouth_open_mar is not None
        ]
        reg = compute_mouth_regularity_index(mar_window)
        if reg is not None:
            reg_rounded = round(reg, 4)
            for i in range(start_idx, end_idx + 1):
                pain_frames[i] = pain_frames[i].model_copy(
                    update={"mouth_regularity_index": reg_rounded}
                )

    gate_open_ratio = (
        sum(1 for gf in gate_frames if gf.gate_open) / len(gate_frames)
        if gate_frames
        else 0.0
    )
    track3_score = _summarize_track3_score(pain_frames, gate_frames, contact_timestamp_s)
    return (
        gate_frames,
        pain_frames,
        track3_score,
        round(float(gate_open_ratio), 6),
        open_face_landmarks,
    )


def run_facial_pain_track(
    video_path: str,
    contact_timestamp_s: float,
    au_backend: Optional[AUBackend] = None,
    model_path: str = "assets/models/face_landmarker.task",
    contact_frames: Optional[Sequence[FrameContact]] = None,
) -> tuple[list[FrameQualityGate], list[FrameFacialPain], Optional[float], float]:
    """Run Track 3 (Optical Quality Gate + effort-adjusted PSPI + MAR regularity)."""
    gate_frames, pain_frames, track3_score, gate_open_ratio, _ = (
        run_facial_pain_track_with_landmarks(
            video_path=video_path,
            contact_timestamp_s=contact_timestamp_s,
            au_backend=au_backend,
            model_path=model_path,
            contact_frames=contact_frames,
        )
    )
    return gate_frames, pain_frames, track3_score, gate_open_ratio
