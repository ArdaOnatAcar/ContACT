"""End-to-end 3-Track pipeline CLI, diagnostic summary & annotated HUD overlay renderer."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path
from typing import Literal, Optional

import cv2
import numpy as np

from src.body_dive import run_body_dive_track
from src.contact_detector import run_contact_track
from src.face_pain import get_au_backend, run_facial_pain_track_with_landmarks
from src.fusion import fuse_tracks
from src.schemas import (
    DEFAULT_AU_BACKEND,
    POSE_VISIBILITY_THRESHOLD,
    AUBackendName,
    CaseReport,
    ClipMetadata,
    ContactZone,
)

# Standard MediaPipe Pose 33-point skeleton connections for overlay rendering
POSE_CONNECTIONS: tuple[tuple[int, int], ...] = (
    (0, 7), (0, 8), (11, 12),
    (11, 13), (13, 15), (12, 14), (14, 16),
    (11, 23), (12, 24), (23, 24),
    (23, 25), (25, 27), (27, 29), (27, 31),
    (24, 26), (26, 28), (28, 30), (28, 32),
)


def _read_clip_metadata(video_path: Path) -> ClipMetadata:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")
    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if fps <= 0.0:
            fps = 30.0
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = max(1, int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1))
        height = max(1, int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1))
        duration_s = round(frame_count / fps, 6) if frame_count > 0 else 0.0
        return ClipMetadata(
            video_path=str(video_path),
            fps=fps,
            frame_count=frame_count,
            width=width,
            height=height,
            duration_s=duration_s,
        )
    finally:
        cap.release()


def _draw_hud(
    frame: np.ndarray,
    report: CaseReport,
    frame_idx: int,
) -> None:
    """Draw semi-transparent bottom-left diagnostic HUD (avoids top-left scoreboards)."""
    h, w = frame.shape[:2]
    box_w = min(380, max(250, int(w * 0.42)))
    box_h = 158
    pad = 10
    top_y = max(pad, h - box_h - pad)

    overlay = frame.copy()
    cv2.rectangle(overlay, (pad, top_y), (pad + box_w, top_y + box_h), (20, 24, 30), -1)
    cv2.addWeighted(overlay, 0.68, frame, 0.32, 0, frame)
    cv2.rectangle(frame, (pad, top_y), (pad + box_w, top_y + box_h), (120, 140, 160), 1)

    regime_str = (
        "WIDE-ANGLE (2-TRACK)"
        if report.operating_regime == "wide_angle_biomech_only"
        else "CLOSE-UP (3-TRACK)"
    )

    fc = report.contact_frames[frame_idx] if frame_idx < len(report.contact_frames) else None
    bd = report.body_dive_frames[frame_idx] if frame_idx < len(report.body_dive_frames) else None
    gf = report.quality_gate_frames[frame_idx] if frame_idx < len(report.quality_gate_frames) else None
    fp = report.facial_pain_frames[frame_idx] if frame_idx < len(report.facial_pain_frames) else None

    contact_line = f"Contact: {fc.contact_score:.2f} ({fc.estimated_contact_zone})" if fc else "Contact: n/a"
    dive_line = f"Body Dive: {bd.frame_dive_cue_score:.2f}" if bd else "Body Dive: n/a"
    bow_line = f"Archer's Bow: {bd.archers_bow_score:.2f}" if bd else "Archer's Bow: n/a"
    if bd:
        clutch_tag = "MISMATCH" if bd.contact_clutch_mismatch else "OK"
        clutch_line = f"Clutch: {bd.clutched_zone} [{clutch_tag}]"
    else:
        clutch_line = "Clutch: n/a"

    if gf:
        gate_state = "OPEN" if gf.gate_open else "CLOSED"
        gate_color = (80, 225, 100) if gf.gate_open else (70, 70, 245)
        yaw_str = f"{gf.yaw_deg:.0f}d" if gf.yaw_deg is not None else "n/a"
        gate_line = f"Face Gate: {gate_state} | {gf.face_height_px:.0f}px | Yaw {yaw_str}"
    else:
        gate_color = (70, 70, 245)
        gate_line = "Face Gate: CLOSED"

    if fp and fp.pspi_effort_adjusted is not None and gf and gf.gate_open:
        pspi_line = f"Delta-PSPI: {fp.pspi_effort_adjusted:+.2f}"
    else:
        pspi_line = "Delta-PSPI: GATED"

    lines = [
        (f"Regime: {regime_str}", (240, 240, 245)),
        (contact_line, (235, 215, 120)),
        (dive_line, (240, 240, 245)),
        (bow_line, (0, 185, 255) if (bd and bd.archers_bow_score > 0.6) else (220, 225, 230)),
        (clutch_line, (60, 60, 255) if (bd and bd.contact_clutch_mismatch) else (220, 225, 230)),
        (gate_line, gate_color),
        (pspi_line, (120, 235, 140) if "GATED" not in pspi_line else (180, 185, 195)),
    ]

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.45 if w >= 480 else 0.36
    y = top_y + 20
    step_y = 20
    for text, color in lines:
        cv2.putText(frame, text, (pad + 10, y), font, scale, color, 1, cv2.LINE_AA)
        y += step_y


def _select_keyframe_indices(report: CaseReport, fps: float) -> tuple[int, int, int]:
    """Compute (approach_idx, contact_idx, peak_idx) for annotated keyframes.

    For ``closeup_multimodal_3track`` clips, prefer the post-contact open-gate
    frame with maximum ``pspi_effort_adjusted`` so ``keyframe_fall_peak.jpg``
    captures the peak pain grimace with live Face Mesh. Otherwise preserve
    maximum ``frame_dive_cue_score`` selection.
    """
    fps_safe = max(1.0, fps)
    total_est = max(1, len(report.contact_frames) or report.clip_metadata.frame_count)
    contact_idx = max(0, min(total_est - 1, int(round(report.contact_timestamp_s * fps_safe))))
    approach_idx = max(0, min(contact_idx - 1 if contact_idx > 0 else 0, contact_idx - int(round(0.45 * fps_safe))))
    post_start = min(total_est - 1, contact_idx + max(1, int(round(0.25 * fps_safe))))

    fall_idx: Optional[int] = None
    if report.operating_regime == "closeup_multimodal_3track":
        gate_by_idx = {gf.frame_idx: gf for gf in report.quality_gate_frames}
        pain_candidates = [
            fp
            for fp in report.facial_pain_frames
            if fp.frame_idx >= post_start
            and fp.pspi_effort_adjusted is not None
            and gate_by_idx.get(fp.frame_idx) is not None
            and gate_by_idx[fp.frame_idx].gate_open
        ]
        if pain_candidates:
            fall_idx = max(pain_candidates, key=lambda fp: float(fp.pspi_effort_adjusted or 0.0)).frame_idx

    if fall_idx is None:
        post_candidates = [
            bd for bd in report.body_dive_frames if bd.frame_idx >= post_start
        ]
        if post_candidates:
            fall_idx = max(post_candidates, key=lambda b: b.frame_dive_cue_score).frame_idx
        elif report.track2_body_dive.fall_onset_timestamp_s is not None:
            raw_fall = int(round(report.track2_body_dive.fall_onset_timestamp_s * fps_safe))
            fall_idx = raw_fall if raw_fall > contact_idx else post_start
        else:
            fall_idx = min(total_est - 1, contact_idx + int(round(0.60 * fps_safe)))

    fall_idx = max(0, min(total_est - 1, fall_idx))
    return (approach_idx, contact_idx, fall_idx)


def _render_overlay_video(
    input_video: Path,
    output_mp4: Path,
    report: CaseReport,
    open_face_landmarks: dict[int, list[tuple[float, float]]],
) -> Path:
    """Render annotated overlay video and transcode to browser-playable H.264 if ffmpeg exists."""
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_mp4 = output_mp4.with_name(output_mp4.stem + ".tmp.mp4")

    cap = cv2.VideoCapture(str(input_video))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open input video for overlay: {input_video}")

    fps = report.clip_metadata.fps if report.clip_metadata.fps > 0 else 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or report.clip_metadata.width)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or report.clip_metadata.height)
    writer = cv2.VideoWriter(
        str(tmp_mp4),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )
    if not writer.isOpened():
        cap.release()
        raise RuntimeError(f"Failed to open VideoWriter for {tmp_mp4}")

    # Compute 3 distinct chronological full-frame keyframes (never cropped faces)
    approach_idx, contact_idx, fall_idx = _select_keyframe_indices(report, fps)

    keyframe_targets = {
        approach_idx: output_mp4.parent / "keyframe_approach.jpg",
        contact_idx: output_mp4.parent / "keyframe_contact.jpg",
        fall_idx: output_mp4.parent / "keyframe_fall_peak.jpg",
    }
    saved_keyframes: set[Path] = set()
    last_annotated: Optional[np.ndarray] = None

    try:
        frame_idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            fh, fw = frame.shape[:2]

            # Track 1: Target ROI + Contact spike indicator
            if frame_idx < len(report.contact_frames):
                fc = report.contact_frames[frame_idx]
                if fc.target_roi is not None:
                    x1, y1, x2, y2 = [int(round(v)) for v in fc.target_roi.bbox_xyxy]
                    px1, py1, px2, py2 = [int(round(v)) for v in fc.target_roi.padded_bbox_xyxy]
                    cv2.rectangle(frame, (px1, py1), (px2, py2), (180, 180, 90), 1)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (240, 210, 40), 2)
                if abs(fc.timestamp_s - report.contact_timestamp_s) <= 0.12 and fc.contact_score >= 0.4:
                    cv2.putText(
                        frame,
                        f"CONTACT SPIKE ({report.contact_zone})",
                        (max(10, fw - 260), 32),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        (40, 60, 255),
                        2,
                        cv2.LINE_AA,
                    )

            # Track 2: 33-point MediaPipe Pose skeleton
            if frame_idx < len(report.body_dive_frames):
                bd = report.body_dive_frames[frame_idx]
                if bd.landmarks_2d_fullframe is not None:
                    if bd.contact_clutch_mismatch:
                        skel_color = (40, 40, 240)  # Red
                    elif bd.archers_bow_score > 0.6:
                        skel_color = (0, 180, 255)  # Amber
                    else:
                        skel_color = (60, 210, 80)  # Green

                    pts = bd.landmarks_2d_fullframe
                    for a, b in POSE_CONNECTIONS:
                        ax, ay, av = pts[a]
                        bx, by, bv = pts[b]
                        if av >= POSE_VISIBILITY_THRESHOLD and bv >= POSE_VISIBILITY_THRESHOLD:
                            cv2.line(
                                frame,
                                (int(ax * fw), int(ay * fh)),
                                (int(bx * fw), int(by * fh)),
                                skel_color,
                                2,
                                cv2.LINE_AA,
                            )
                    for lx, ly, lv in pts:
                        if lv >= POSE_VISIBILITY_THRESHOLD:
                            cv2.circle(frame, (int(lx * fw), int(ly * fh)), 2, skel_color, -1)

            # Track 3: MediaPipe Face Mesh drawn ONLY when Optical Quality Gate is OPEN
            if frame_idx < len(report.quality_gate_frames) and report.quality_gate_frames[frame_idx].gate_open:
                flms = open_face_landmarks.get(frame_idx)
                if flms:
                    for fx, fy in flms:
                        cv2.circle(frame, (int(fx * fw), int(fy * fh)), 1, (90, 235, 110), -1)

            _draw_hud(frame, report, frame_idx)
            last_annotated = frame
            if frame_idx in keyframe_targets:
                target_file = keyframe_targets[frame_idx]
                cv2.imwrite(str(target_file), frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
                saved_keyframes.add(target_file)
            writer.write(frame)
            frame_idx += 1

        # Guarantee all 3 keyframe files exist even if indices collided
        if last_annotated is not None:
            for kf_path in (
                output_mp4.parent / "keyframe_approach.jpg",
                output_mp4.parent / "keyframe_contact.jpg",
                output_mp4.parent / "keyframe_fall_peak.jpg",
            ):
                if not kf_path.exists():
                    cv2.imwrite(str(kf_path), last_annotated, [cv2.IMWRITE_JPEG_QUALITY, 90])
    finally:
        cap.release()
        writer.release()

    # Transcode to browser-playable H.264 if ffmpeg is available
    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin:
        cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            str(tmp_mp4),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]
        try:
            proc = subprocess.run(
                cmd,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=120,
            )
            if proc.returncode == 0 and output_mp4.exists() and output_mp4.stat().st_size > 0:
                tmp_mp4.unlink(missing_ok=True)
                return output_mp4
        except (OSError, subprocess.TimeoutExpired):
            pass

    os.replace(tmp_mp4, output_mp4)
    return output_mp4


def format_diagnostic_table(report: CaseReport) -> str:
    """Format a concise diagnostic summary table for CLI output."""
    s = report.track2_body_dive
    latency_str = (
        f"{s.contact_to_fall_latency_s:+.2f} s"
        if s.contact_to_fall_latency_s is not None
        else "n/a"
    )
    clutched_counts: dict[str, int] = {}
    for bd in report.body_dive_frames:
        if bd.timestamp_s >= report.contact_timestamp_s - 0.05 and bd.clutched_zone != "none":
            clutched_counts[bd.clutched_zone] = clutched_counts.get(bd.clutched_zone, 0) + 1
    primary_clutch = max(clutched_counts, key=clutched_counts.get) if clutched_counts else "none"
    max_face_px = max((gf.face_height_px for gf in report.quality_gate_frames), default=0.0)
    t3_str = f"{report.track3_facial_score:.2f}" if report.track3_facial_score is not None else "GATED (0.0 weight)"

    rows = [
        ("Operating Regime", report.operating_regime),
        ("Contact Timestamp", f"{report.contact_timestamp_s:.2f} s"),
        ("Contact Zone (Track 1)", report.contact_zone),
        ("Clutched Zone (Track 2)", primary_clutch),
        ("Fall Onset Latency", latency_str),
        ("Peak Archer's Bow Score", f"{s.peak_archers_bow_score:.2f}"),
        ("Pose Coverage Ratio", f"{s.pose_coverage_ratio * 100:.1f}%"),
        ("Facial Gate Open %", f"{report.gate_open_ratio * 100:.1f}%"),
        ("Max Face Height (px)", f"{max_face_px:.1f} px"),
        ("Track 1 Contact Score", f"{report.track1_contact_score:.2f}"),
        ("Track 2 Body Dive Score", f"{s.overall_body_dive_score:.2f}"),
        ("Track 3 Facial Score", t3_str),
        ("Fused Review Score", f"{report.fused_simulation_risk_score:.2f}"),
        ("Congruence Label", report.congruence_label),
    ]
    key_w = max(len(k) for k, _ in rows)
    lines = ["=" * (key_w + 46)]
    for k, v in rows:
        lines.append(f"{k:<{key_w}} | {v}")
    lines.append("=" * (key_w + 46))
    return "\n".join(lines)


def run_pipeline(
    input_video: str | Path,
    output_dir: str | Path,
    pose_model: Literal["lite", "full"] = "lite",
    au_backend: AUBackendName = DEFAULT_AU_BACKEND,
    render_overlay: bool = True,
    replay_speed: float = 1.0,
    target_point_norm: Optional[tuple[float, float]] = None,
    target_track_id: Optional[int] = None,
    contact_timestamp_override: Optional[float] = None,
    contact_zone_override: Optional[ContactZone] = None,
) -> tuple[CaseReport, Path, Optional[Path]]:
    """Run Track 1 -> Track 2 -> Track 3 -> Adaptive Fusion and save artifacts."""
    in_path = Path(input_video)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    clip_meta = _read_clip_metadata(in_path)

    # Track 1: Contact & Approach Kinematics
    contact_frames, contact_ts, contact_zone = run_contact_track(
        str(in_path),
        target_point_norm=target_point_norm,
        target_track_id=target_track_id,
    )

    used_external_contact_anchor = False
    if (
        contact_timestamp_override is not None
        and max((fc.contact_score for fc in contact_frames), default=0.0) < 0.05
    ):
        anchored_ts = float(np.clip(contact_timestamp_override, 0.0, max(0.0, clip_meta.duration_s)))
        anchored_zone: ContactZone = contact_zone_override or "head_face"
        contact_frames = [
            fc.model_copy(
                update={
                    "contact_score": round(
                        float(0.85 * np.exp(-0.5 * ((fc.timestamp_s - anchored_ts) / 0.25) ** 2)),
                        4,
                    ),
                    "estimated_contact_zone": (
                        anchored_zone if abs(fc.timestamp_s - anchored_ts) <= 0.35 else "none"
                    ),
                }
            )
            for fc in contact_frames
        ]
        contact_ts = anchored_ts
        contact_zone = anchored_zone
        used_external_contact_anchor = True

    # Track 2: Body-Language Dive Cues (Morris & Lewis, 2010)
    pose_model_path = (
        "assets/models/pose_landmarker_lite.task"
        if pose_model == "lite"
        else "assets/models/pose_landmarker_full.task"
    )
    body_dive_frames, body_dive_summary = run_body_dive_track(
        video_path=str(in_path),
        contact_frames=contact_frames,
        contact_timestamp_s=contact_ts,
        pose_model_path=pose_model_path,
        replay_speed=replay_speed,
    )

    # Track 3: Quality-Gated Facial Pain Dynamics (locked in-memory to Track 1 target_roi)
    backend_obj = get_au_backend(au_backend)
    gate_frames, pain_frames, track3_score, gate_open_ratio, open_face_lms = (
        run_facial_pain_track_with_landmarks(
            video_path=str(in_path),
            contact_timestamp_s=contact_ts,
            au_backend=backend_obj,
            contact_frames=contact_frames,
        )
    )

    # Adaptive Late Fusion
    report = fuse_tracks(
        clip_metadata=clip_meta,
        contact_frames=contact_frames,
        contact_timestamp_s=contact_ts,
        contact_zone=contact_zone,
        body_dive_frames=body_dive_frames,
        body_dive_summary=body_dive_summary,
        quality_gate_frames=gate_frames,
        facial_pain_frames=pain_frames,
        track3_facial_score=track3_score,
        gate_open_ratio=gate_open_ratio,
    )
    if used_external_contact_anchor:
        report.explanation_flags.append(
            f"Single-player close-up ISO: impact timestamp anchored externally at {contact_ts:.2f}s ({contact_zone})"
        )

    report_json_path = report.to_json_file(out_path / "report.json")
    overlay_path: Optional[Path] = None
    if render_overlay:
        overlay_path = _render_overlay_video(
            input_video=in_path,
            output_mp4=out_path / "overlay.mp4",
            report=report,
            open_face_landmarks=open_face_lms,
        )

    return report, report_json_path, overlay_path


def _parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the 3-Track Football Foul & Dive Congruence decision-support pipeline."
    )
    parser.add_argument("--input", required=True, help="Input football clip path (MP4/MOV/AVI).")
    parser.add_argument("--out", required=True, help="Output directory for report.json and overlay.mp4.")
    parser.add_argument(
        "--pose-model",
        choices=["lite", "full"],
        default="lite",
        help="MediaPipe PoseLandmarker model variant (default: lite).",
    )
    parser.add_argument(
        "--au-backend",
        choices=["mediapipe_proxy", "libreface"],
        default=DEFAULT_AU_BACKEND,
        help="Track 3 AU backend (default: mediapipe_proxy with graceful fallback).",
    )
    parser.add_argument(
        "--replay-speed",
        type=float,
        default=1.0,
        help="Slow-motion replay factor (e.g. 4.0 for 4x slow-mo replay; default: 1.0).",
    )
    parser.add_argument(
        "--target-point",
        type=str,
        default=None,
        help="Optional normalized 'x,y' hint (e.g. '0.35,0.48') to lock Track 1 onto a specific player.",
    )
    parser.add_argument(
        "--target-track-id",
        type=int,
        default=None,
        help="Optional explicit track ID to lock Track 1 target_roi onto a specific athlete.",
    )
    parser.add_argument(
        "--contact-time",
        type=float,
        default=None,
        help="Optional known impact timestamp (s) for single-player close-up ISO clips without a 2-player pair.",
    )
    parser.add_argument(
        "--contact-zone",
        choices=["lower_body", "torso", "head_face", "none"],
        default=None,
        help="Optional known impact zone paired with --contact-time.",
    )
    parser.add_argument(
        "--no-overlay",
        action="store_true",
        help="Skip rendering annotated overlay.mp4.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = _parse_args(argv)
    target_pt: Optional[tuple[float, float]] = None
    if args.target_point:
        parts = [p.strip() for p in args.target_point.split(",")]
        if len(parts) == 2:
            target_pt = (float(parts[0]), float(parts[1]))
    report, report_path, overlay_path = run_pipeline(
        input_video=args.input,
        output_dir=args.out,
        pose_model=args.pose_model,
        au_backend=args.au_backend,
        render_overlay=not args.no_overlay,
        replay_speed=args.replay_speed,
        target_point_norm=target_pt,
        target_track_id=args.target_track_id,
        contact_timestamp_override=args.contact_time,
        contact_zone_override=args.contact_zone,
    )
    print(format_diagnostic_table(report))
    print(f"Saved report : {report_path}")
    if overlay_path is not None:
        print(f"Saved overlay: {overlay_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
