"""Track 2: MediaPipe PoseLandmarker + Morris & Lewis (2010) body-language dive cues.

Scientific guardrails (see AGENTS.md):
- Morris & Lewis body-language cues are review prompts / kinematic anomaly indicators,
  NOT proof of deceptive intent.
- Every frame's dive cues are weighted/gated by mean landmark visibility (threshold 0.5).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Sequence

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from src.schemas import (
    MEDIAPIPE_POSE_LANDMARK_COUNT,
    POSE_VISIBILITY_THRESHOLD,
    BodyDiveSummary,
    ClutchedZone,
    ContactZone,
    FrameBodyDive,
    FrameContact,
)

# Exact MediaPipe Pose landmark indices
NOSE = 0
LEFT_EAR = 7
RIGHT_EAR = 8
LEFT_SHOULDER = 11
RIGHT_SHOULDER = 12
LEFT_ELBOW = 13
RIGHT_ELBOW = 14
LEFT_WRIST = 15
RIGHT_WRIST = 16
LEFT_HIP = 23
RIGHT_HIP = 24
LEFT_KNEE = 25
RIGHT_KNEE = 26
LEFT_ANKLE = 27
RIGHT_ANKLE = 28
LEFT_HEEL = 29
RIGHT_HEEL = 30
LEFT_FOOT_INDEX = 31
RIGHT_FOOT_INDEX = 32

KEY_JOINT_INDICES = (
    NOSE,
    LEFT_EAR,
    RIGHT_EAR,
    LEFT_SHOULDER,
    RIGHT_SHOULDER,
    LEFT_WRIST,
    RIGHT_WRIST,
    LEFT_HIP,
    RIGHT_HIP,
    LEFT_KNEE,
    RIGHT_KNEE,
    LEFT_ANKLE,
    RIGHT_ANKLE,
)


def compute_angle_3d(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Compute interior angle (degrees in [0, 180]) at vertex b formed by points a-b-c."""
    ba = np.asarray(a[:3], dtype=np.float64) - np.asarray(b[:3], dtype=np.float64)
    bc = np.asarray(c[:3], dtype=np.float64) - np.asarray(b[:3], dtype=np.float64)
    norm_ba = float(np.linalg.norm(ba))
    norm_bc = float(np.linalg.norm(bc))
    if norm_ba < 1e-8 or norm_bc < 1e-8:
        return 180.0
    cos_ang = float(np.clip(np.dot(ba, bc) / (norm_ba * norm_bc), -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_ang)))


def remap_landmarks_to_fullframe(
    crop_landmarks_2d: Sequence[tuple[float, float, float]],
    crop_bbox_xyxy: tuple[float, float, float, float],
    frame_w: int,
    frame_h: int,
) -> list[tuple[float, float, float]]:
    """Remap normalized [0, 1] crop landmarks back to normalized full-frame coordinates."""
    cx1, cy1, cx2, cy2 = crop_bbox_xyxy
    crop_w = max(1.0, cx2 - cx1)
    crop_h = max(1.0, cy2 - cy1)
    safe_w = max(1.0, float(frame_w))
    safe_h = max(1.0, float(frame_h))

    remapped: list[tuple[float, float, float]] = []
    for lx, ly, vis in crop_landmarks_2d:
        fx = float(np.clip((cx1 + lx * crop_w) / safe_w, 0.0, 1.0))
        fy = float(np.clip((cy1 + ly * crop_h) / safe_h, 0.0, 1.0))
        fv = float(np.clip(vis, 0.0, 1.0))
        remapped.append((fx, fy, fv))
    return remapped


def _midpoint(world_lm: np.ndarray, idx_a: int, idx_b: int) -> np.ndarray:
    return 0.5 * (world_lm[idx_a, :3] + world_lm[idx_b, :3])


def compute_mean_visibility(world_lm: np.ndarray, indices: Sequence[int] = KEY_JOINT_INDICES) -> float:
    """Mean landmark visibility across the specified joint indices."""
    if world_lm.shape[0] < MEDIAPIPE_POSE_LANDMARK_COUNT or world_lm.shape[1] < 4:
        return 0.0
    return float(np.clip(np.mean(world_lm[list(indices), 3]), 0.0, 1.0))


def compute_archers_bow_features(
    world_lm: np.ndarray,
) -> tuple[float, float, bool, float]:
    """Compute Morris & Lewis (2010) Archer's Bow features from hip-centered 3D world landmarks.

    MediaPipe world coordinates are in meters, hip-centered, with +y downward, -y upward,
    and -z pointing toward the camera.

    Returns:
        (archers_bow_score, torso_arch_deg, arms_raised_nonprotective, bilateral_knee_flex_deg)
    """
    hip_mid = _midpoint(world_lm, LEFT_HIP, RIGHT_HIP)
    shoulder_mid = _midpoint(world_lm, LEFT_SHOULDER, RIGHT_SHOULDER)
    head_mid = (world_lm[NOSE, :3] + world_lm[LEFT_EAR, :3] + world_lm[RIGHT_EAR, :3]) / 3.0

    # Torso arch / backward head-shoulder extension angle
    torso_vec = shoulder_mid - hip_mid
    head_vec = head_mid - shoulder_mid
    torso_norm = float(np.linalg.norm(torso_vec))
    head_norm = float(np.linalg.norm(head_vec))
    if torso_norm > 1e-6 and head_norm > 1e-6:
        cos_ext = float(np.clip(np.dot(torso_vec, head_vec) / (torso_norm * head_norm), -1.0, 1.0))
        torso_arch_deg = float(np.degrees(np.arccos(cos_ext)))
    else:
        torso_arch_deg = 0.0

    # Backward torso tilt contributes subtly when torso leans past vertical (+z is backward)
    arch_component = float(np.clip((torso_arch_deg - 10.0) / 35.0, 0.0, 1.0))

    # Non-protective arms: both wrists elevated above or near shoulder/chest line
    # (in +y downward coords, smaller y means higher!)
    l_wrist_y = float(world_lm[LEFT_WRIST, 1])
    r_wrist_y = float(world_lm[RIGHT_WRIST, 1])
    shoulder_y = float(shoulder_mid[1])
    arms_raised_nonprotective = (l_wrist_y < shoulder_y + 0.08) and (r_wrist_y < shoulder_y + 0.08)
    l_arm_score = float(np.clip((shoulder_y + 0.12 - l_wrist_y) / 0.30, 0.0, 1.0))
    r_arm_score = float(np.clip((shoulder_y + 0.12 - r_wrist_y) / 0.30, 0.0, 1.0))
    arms_component = 0.5 * (l_arm_score + r_arm_score)

    # Bilateral knee flexion (< 120 deg on both knees)
    l_knee_deg = compute_angle_3d(world_lm[LEFT_HIP], world_lm[LEFT_KNEE], world_lm[LEFT_ANKLE])
    r_knee_deg = compute_angle_3d(world_lm[RIGHT_HIP], world_lm[RIGHT_KNEE], world_lm[RIGHT_ANKLE])
    bilateral_knee_flex_deg = float(np.clip(0.5 * (l_knee_deg + r_knee_deg), 0.0, 180.0))

    both_flexed = (l_knee_deg < 120.0) and (r_knee_deg < 120.0)
    knee_flex_raw = float(np.clip((155.0 - bilateral_knee_flex_deg) / 65.0, 0.0, 1.0))
    knee_component = knee_flex_raw if both_flexed else knee_flex_raw * 0.45

    archers_bow_score = float(
        np.clip(0.40 * arch_component + 0.35 * arms_component + 0.25 * knee_component, 0.0, 1.0)
    )
    return archers_bow_score, torso_arch_deg, arms_raised_nonprotective, bilateral_knee_flex_deg


def detect_clutched_zone(world_lm: np.ndarray) -> ClutchedZone:
    """Detect whether either wrist (15/16) is clutching head_face, torso, or lower_body."""
    wrists = [world_lm[LEFT_WRIST, :3], world_lm[RIGHT_WRIST, :3]]
    zones: dict[ClutchedZone, tuple[list[int], float]] = {
        "head_face": ([NOSE, LEFT_EAR, RIGHT_EAR], 0.28),
        "torso": ([LEFT_SHOULDER, RIGHT_SHOULDER, LEFT_HIP, RIGHT_HIP], 0.25),
        "lower_body": ([LEFT_KNEE, RIGHT_KNEE, LEFT_ANKLE, RIGHT_ANKLE], 0.30),
    }

    best_zone: ClutchedZone = "none"
    best_dist = float("inf")
    for zone_name, (targets, threshold) in zones.items():
        min_d = min(
            float(np.linalg.norm(wrist - world_lm[tidx, :3]))
            for wrist in wrists
            for tidx in targets
        )
        if min_d <= threshold and min_d < best_dist:
            best_dist = min_d
            best_zone = zone_name

    return best_zone


def _is_clutch_mismatch(clutched: ClutchedZone, contact_zone: ContactZone) -> bool:
    if clutched == "none":
        return False
    if contact_zone == "none":
        return True
    return clutched != contact_zone


def _compute_temporal_discontinuity_score(latency_s: Optional[float]) -> float:
    """Score contact-to-fall reaction latency anomaly in [0, 1]."""
    if latency_s is None:
        return 0.0
    if latency_s < -0.10:
        # Pre-emptive collapse before contact
        return float(np.clip(0.65 + min(0.35, abs(latency_s + 0.10) * 0.8), 0.0, 1.0))
    if 0.25 <= latency_s <= 1.20:
        # Delayed collapse after contact
        if latency_s <= 0.65:
            return float(np.clip(0.55 + ((latency_s - 0.25) / 0.40) * 0.40, 0.0, 1.0))
        return float(np.clip(0.95 - ((latency_s - 0.65) / 0.55) * 0.25, 0.0, 1.0))
    if latency_s > 1.20:
        return 0.45
    # Immediate/natural reaction (-0.10 <= latency < 0.25)
    return float(np.clip(max(0.0, latency_s - 0.10) / 0.30 * 0.25, 0.0, 0.25))


def analyze_pose_sequence(
    world_landmarks_seq: Sequence[Optional[np.ndarray]],
    fullframe_2d_seq: Sequence[Optional[list[tuple[float, float, float]]]],
    contact_frames: Sequence[FrameContact],
    contact_timestamp_s: float,
    fps: float,
    replay_speed: float = 1.0,
) -> tuple[list[FrameBodyDive], BodyDiveSummary]:
    """Aggregate per-frame pose landmarks into FrameBodyDive list & BodyDiveSummary."""
    n_frames = len(world_landmarks_seq)
    if n_frames == 0:
        return [], BodyDiveSummary(
            fall_onset_timestamp_s=None,
            contact_to_fall_latency_s=None,
            temporal_discontinuity_score=0.0,
            ballistic_exaggeration_score=0.0,
            peak_archers_bow_score=0.0,
            contact_clutch_mismatch_score=0.0,
            protective_reflex_deficit_score=0.0,
            pose_coverage_ratio=0.0,
            overall_body_dive_score=0.0,
        )

    safe_fps = float(fps) if fps > 0.0 else 30.0

    # Determine primary Track 1 contact zone near contact_timestamp_s
    peak_contact_zone: ContactZone = "none"
    if contact_frames:
        nearest = min(contact_frames, key=lambda fc: abs(fc.timestamp_s - contact_timestamp_s))
        peak_contact_zone = nearest.estimated_contact_zone
        if peak_contact_zone == "none":
            nearby = [
                fc.estimated_contact_zone
                for fc in contact_frames
                if abs(fc.timestamp_s - contact_timestamp_s) <= 0.15
                and fc.estimated_contact_zone != "none"
            ]
            if nearby:
                peak_contact_zone = max(set(nearby), key=nearby.count)

    # Extract normalized hip y/x trajectory from full-frame 2D landmarks for velocity
    hip_y = np.full(n_frames, np.nan, dtype=np.float64)
    hip_x = np.full(n_frames, np.nan, dtype=np.float64)
    for idx in range(n_frames):
        lm2d = fullframe_2d_seq[idx] if idx < len(fullframe_2d_seq) else None
        if lm2d is not None and len(lm2d) == MEDIAPIPE_POSE_LANDMARK_COUNT:
            hip_x[idx] = 0.5 * (lm2d[LEFT_HIP][0] + lm2d[RIGHT_HIP][0])
            hip_y[idx] = 0.5 * (lm2d[LEFT_HIP][1] + lm2d[RIGHT_HIP][1])

    valid_hip = np.where(~np.isnan(hip_y))[0]
    if len(valid_hip) >= 2:
        hip_y_interp = np.interp(np.arange(n_frames), valid_hip, hip_y[valid_hip])
        hip_x_interp = np.interp(np.arange(n_frames), valid_hip, hip_x[valid_hip])
        hip_vel_y = np.gradient(hip_y_interp, 1.0 / safe_fps)
        hip_vel_x = np.gradient(hip_x_interp, 1.0 / safe_fps)
    else:
        hip_vel_y = np.zeros(n_frames, dtype=np.float64)
        hip_vel_x = np.zeros(n_frames, dtype=np.float64)

    dive_frames: list[FrameBodyDive] = []
    torso_tilts_deg: list[float] = []
    confident_count = 0

    for idx in range(n_frames):
        ts = round(idx / safe_fps, 6)
        wlm = world_landmarks_seq[idx]
        lm2d = fullframe_2d_seq[idx] if idx < len(fullframe_2d_seq) else None
        vy = float(hip_vel_y[idx])

        if wlm is None or wlm.shape != (MEDIAPIPE_POSE_LANDMARK_COUNT, 4):
            torso_tilts_deg.append(0.0)
            dive_frames.append(
                FrameBodyDive(
                    frame_idx=idx,
                    timestamp_s=ts,
                    pose_visibility=0.0,
                    archers_bow_score=0.0,
                    torso_arch_deg=0.0,
                    arms_raised_nonprotective=False,
                    bilateral_knee_flex_deg=180.0,
                    hip_vertical_vel=round(vy, 6),
                    clutched_zone="none",
                    contact_clutch_mismatch=False,
                    frame_dive_cue_score=0.0,
                    landmarks_2d_fullframe=lm2d,
                )
            )
            continue

        vis = compute_mean_visibility(wlm)
        if vis >= POSE_VISIBILITY_THRESHOLD:
            confident_count += 1

        # Torso tilt relative to vertical up vector (0, -1, 0)
        hip_mid = _midpoint(wlm, LEFT_HIP, RIGHT_HIP)
        shoulder_mid = _midpoint(wlm, LEFT_SHOULDER, RIGHT_SHOULDER)
        torso_vec = shoulder_mid - hip_mid
        tnorm = float(np.linalg.norm(torso_vec))
        if tnorm > 1e-6:
            cos_v = float(np.clip(np.dot(torso_vec / tnorm, np.array([0.0, -1.0, 0.0])), -1.0, 1.0))
            torso_tilt = float(np.degrees(np.arccos(cos_v)))
        else:
            torso_tilt = 0.0
        torso_tilts_deg.append(torso_tilt)

        raw_bow, torso_arch, arms_raised, knee_deg = compute_archers_bow_features(wlm)
        clutched = detect_clutched_zone(wlm)
        mismatch = (ts >= contact_timestamp_s - 0.05) and _is_clutch_mismatch(clutched, peak_contact_zone)

        # Track 2 Pose Gate: weight cues by landmark visibility; low-conf (<0.5) strongly downweighted
        gate_weight = vis if vis >= POSE_VISIBILITY_THRESHOLD else vis * 0.25
        weighted_bow = float(np.clip(raw_bow * gate_weight, 0.0, 1.0))
        frame_cue = float(
            np.clip(
                (0.55 * raw_bow + 0.25 * (1.0 if arms_raised else 0.0) + 0.20 * (1.0 if mismatch else 0.0))
                * gate_weight,
                0.0,
                1.0,
            )
        )

        dive_frames.append(
            FrameBodyDive(
                frame_idx=idx,
                timestamp_s=ts,
                pose_visibility=round(vis, 6),
                archers_bow_score=round(weighted_bow, 6),
                torso_arch_deg=round(torso_arch, 4),
                arms_raised_nonprotective=bool(arms_raised),
                bilateral_knee_flex_deg=round(knee_deg, 4),
                hip_vertical_vel=round(vy, 6),
                clutched_zone=clutched,
                contact_clutch_mismatch=bool(mismatch and vis >= POSE_VISIBILITY_THRESHOLD),
                frame_dive_cue_score=round(frame_cue, 6),
                landmarks_2d_fullframe=lm2d,
            )
        )

    pose_coverage_ratio = float(np.clip(confident_count / max(1, n_frames), 0.0, 1.0))

    # Fall onset detection within plausible window around contact (2 consecutive frames or final frame)
    safe_replay_speed = max(0.1, float(replay_speed))
    win_start = max(0.0, contact_timestamp_s - 0.60 * safe_replay_speed)
    win_end = contact_timestamp_s + 1.50 * safe_replay_speed

    def _is_fall_frame(i: int) -> bool:
        df = dive_frames[i]
        return (
            df.pose_visibility >= POSE_VISIBILITY_THRESHOLD
            and (df.hip_vertical_vel > 0.20 or torso_tilts_deg[i] > 32.0)
        )

    fall_onset_idx: Optional[int] = None
    for idx, df in enumerate(dive_frames):
        if df.timestamp_s < win_start or df.timestamp_s > win_end:
            continue
        if _is_fall_frame(idx):
            if idx + 1 >= n_frames or _is_fall_frame(idx + 1):
                fall_onset_idx = idx
                break

    fall_onset_ts = round(fall_onset_idx / safe_fps, 6) if fall_onset_idx is not None else None
    latency_s = (
        round(fall_onset_ts - contact_timestamp_s, 6)
        if fall_onset_ts is not None
        else None
    )
    adjusted_latency_s = (
        latency_s / safe_replay_speed if latency_s is not None else None
    )
    temporal_score = _compute_temporal_discontinuity_score(adjusted_latency_s)

    # Peak Archer's Bow over confident frames
    confident_frames = [df for df in dive_frames if df.pose_visibility >= POSE_VISIBILITY_THRESHOLD]
    peak_bow = max((df.archers_bow_score for df in confident_frames), default=0.0)

    # Protective reflex deficit: fraction of fall-phase / post-contact frames with raised arms
    post_frames = [df for df in confident_frames if df.timestamp_s >= contact_timestamp_s]
    if post_frames:
        protective_deficit = float(
            sum(1.0 for df in post_frames if df.arms_raised_nonprotective) / len(post_frames)
        )
    else:
        protective_deficit = 0.0

    # Contact-clutch mismatch score: sustained post-contact mismatch ratio scaled smoothly
    if post_frames:
        mismatch_ratio = sum(1.0 for df in post_frames if df.contact_clutch_mismatch) / len(post_frames)
        clutch_mismatch_score = float(np.clip(mismatch_ratio * 1.6, 0.0, 1.0))
    else:
        clutch_mismatch_score = 0.0

    # Ballistic continuity / exaggeration: compare Track 1 closing velocity vs post-contact hop/recoil
    pre_closing_vels = [
        max(0.0, fc.closing_velocity_norm)
        for fc in contact_frames
        if contact_timestamp_s - 0.35 <= fc.timestamp_s <= contact_timestamp_s
    ]
    mean_closing_vel = float(np.mean(pre_closing_vels)) if pre_closing_vels else 0.0

    post_indices = [
        i for i in range(n_frames)
        if (i / safe_fps) >= contact_timestamp_s and dive_frames[i].pose_visibility >= POSE_VISIBILITY_THRESHOLD
    ]
    if post_indices:
        # Upward hop corresponds to negative hip_vertical_vel
        peak_upward_hop = max(0.0, float(-np.min(hip_vel_y[post_indices])))
        peak_horiz_spike = float(np.max(np.abs(hip_vel_x[post_indices])))
        expected_recoil = 0.15 + 0.35 * mean_closing_vel
        excess_ratio = max(0.0, (peak_upward_hop + 0.35 * peak_horiz_spike) - expected_recoil)
        ballistic_score = float(np.clip(excess_ratio / 0.55, 0.0, 1.0))
    else:
        ballistic_score = 0.0

    overall_score = float(
        np.clip(
            0.30 * peak_bow
            + 0.22 * temporal_score
            + 0.20 * clutch_mismatch_score
            + 0.15 * ballistic_score
            + 0.13 * protective_deficit,
            0.0,
            1.0,
        )
    )

    summary = BodyDiveSummary(
        fall_onset_timestamp_s=fall_onset_ts,
        contact_to_fall_latency_s=latency_s,
        temporal_discontinuity_score=round(temporal_score, 6),
        ballistic_exaggeration_score=round(ballistic_score, 6),
        peak_archers_bow_score=round(peak_bow, 6),
        contact_clutch_mismatch_score=round(clutch_mismatch_score, 6),
        protective_reflex_deficit_score=round(protective_deficit, 6),
        pose_coverage_ratio=round(pose_coverage_ratio, 6),
        overall_body_dive_score=round(overall_score, 6),
    )
    return dive_frames, summary


def _extract_landmarks_arrays(
    result: Any,
    crop_box: tuple[float, float, float, float],
    frame_w: int,
    frame_h: int,
) -> tuple[Optional[np.ndarray], Optional[list[tuple[float, float, float]]]]:
    if not result.pose_landmarks or not result.pose_world_landmarks:
        return None, None
    lm2d_raw = result.pose_landmarks[0]
    wlm_raw = result.pose_world_landmarks[0]
    if len(lm2d_raw) != MEDIAPIPE_POSE_LANDMARK_COUNT or len(wlm_raw) != MEDIAPIPE_POSE_LANDMARK_COUNT:
        return None, None

    crop_2d = [(float(p.x), float(p.y), float(getattr(p, "visibility", 1.0) or 0.0)) for p in lm2d_raw]
    full_2d = remap_landmarks_to_fullframe(crop_2d, crop_box, frame_w, frame_h)
    wlm = np.array(
        [[float(p.x), float(p.y), float(p.z), float(getattr(p, "visibility", 1.0) or 0.0)] for p in wlm_raw],
        dtype=np.float64,
    )
    return wlm, full_2d


def run_body_dive_track(
    video_path: str,
    contact_frames: list[FrameContact],
    contact_timestamp_s: float,
    pose_model_path: str = "assets/models/pose_landmarker_full.task",
    replay_speed: float = 1.0,
) -> tuple[list[FrameBodyDive], BodyDiveSummary]:
    """Run Track 2 (MediaPipe PoseLandmarker on Track 1 padded ROI + Morris & Lewis cues)."""
    vpath = Path(video_path)
    if not vpath.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    mpath = Path(pose_model_path)
    if not mpath.exists():
        raise FileNotFoundError(f"Pose model file not found: {pose_model_path}")

    cap = cv2.VideoCapture(str(vpath))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")

    # Load model via buffer to avoid Windows '#' path issues in MediaPipe C++ loader
    model_buffer = mpath.read_bytes()
    options = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=model_buffer),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.4,
        min_pose_presence_confidence=0.4,
        min_tracking_confidence=0.4,
    )

    world_seq: list[Optional[np.ndarray]] = []
    full2d_seq: list[Optional[list[tuple[float, float, float]]]] = []

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if fps <= 0.0:
            fps = 30.0
        with vision.PoseLandmarker.create_from_options(options) as landmarker:
            frame_idx = 0
            prev_ts_ms = -1
            while True:
                ok, frame_bgr = cap.read()
                if not ok:
                    break
                fh, fw = frame_bgr.shape[:2]

                # Use Track 1 padded ROI when valid, else fallback to full frame
                crop_box = (0.0, 0.0, float(fw), float(fh))
                if frame_idx < len(contact_frames) and contact_frames[frame_idx].target_roi is not None:
                    pb = contact_frames[frame_idx].target_roi.padded_bbox_xyxy  # type: ignore[union-attr]
                    if (pb[2] - pb[0]) >= 8.0 and (pb[3] - pb[1]) >= 8.0:
                        crop_box = pb

                ix1 = max(0, min(fw - 1, int(np.floor(crop_box[0]))))
                iy1 = max(0, min(fh - 1, int(np.floor(crop_box[1]))))
                ix2 = max(ix1 + 1, min(fw, int(np.ceil(crop_box[2]))))
                iy2 = max(iy1 + 1, min(fh, int(np.ceil(crop_box[3]))))
                crop_bgr = frame_bgr[iy1:iy2, ix1:ix2]
                crop_rgb = np.ascontiguousarray(cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB))

                ts_ms = max(prev_ts_ms + 1, int(round((frame_idx / fps) * 1000.0)))
                prev_ts_ms = ts_ms
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=crop_rgb)
                result = landmarker.detect_for_video(mp_image, ts_ms)

                wlm, full2d = _extract_landmarks_arrays(
                    result,
                    (float(ix1), float(iy1), float(ix2), float(iy2)),
                    fw,
                    fh,
                )
                world_seq.append(wlm)
                full2d_seq.append(full2d)
                frame_idx += 1
    finally:
        cap.release()

    return analyze_pose_sequence(
        world_landmarks_seq=world_seq,
        fullframe_2d_seq=full2d_seq,
        contact_frames=contact_frames,
        contact_timestamp_s=contact_timestamp_s,
        fps=fps,
        replay_speed=replay_speed,
    )
