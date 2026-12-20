"""Track 1: YOLOv8n player detection, IoU tracking, contact scoring & ROI extraction."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment

from src.schemas import ContactZone, FrameContact, PlayerROI

BoxXYXY = tuple[float, float, float, float]
Detection = tuple[BoxXYXY, float]
TrackedDetection = tuple[int, BoxXYXY, float]  # (track_id, bbox_xyxy, confidence)
DetectorFn = Callable[[np.ndarray, int], list[Detection]]


def compute_iou(box_a: BoxXYXY, box_b: BoxXYXY) -> float:
    """Compute Intersection-over-Union (IoU) between two xyxy boxes."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    denom = area_a + area_b - inter
    return float(inter / denom) if denom > 0.0 else 0.0


def _box_center(box: BoxXYXY) -> tuple[float, float]:
    return ((box[0] + box[2]) * 0.5, (box[1] + box[3]) * 0.5)


def _box_height(box: BoxXYXY) -> float:
    return max(1.0, box[3] - box[1])


def pad_bbox(
    bbox_xyxy: BoxXYXY,
    frame_w: int,
    frame_h: int,
    pad_ratio: float = 0.35,
) -> BoxXYXY:
    """Expand a bounding box by pad_ratio on each side, clamped to frame bounds."""
    x1, y1, x2, y2 = bbox_xyxy
    w = max(0.0, x2 - x1)
    h = max(0.0, y2 - y1)
    px = w * pad_ratio
    py = h * pad_ratio
    return (
        float(max(0.0, min(float(frame_w), x1 - px))),
        float(max(0.0, min(float(frame_h), y1 - py))),
        float(max(0.0, min(float(frame_w), x2 + px))),
        float(max(0.0, min(float(frame_h), y2 + py))),
    )


def estimate_contact_zone(
    box_a: BoxXYXY,
    box_b: BoxXYXY,
    iou: float,
    dist_norm: float,
    contact_dist_threshold: float = 1.15,
) -> ContactZone:
    """Estimate coarse impact zone relative to target player box_a."""
    if iou <= 0.01 and dist_norm > contact_dist_threshold:
        return "none"

    ay1, ay2 = box_a[1], box_a[3]
    ah = max(1.0, ay2 - ay1)

    iy1 = max(ay1, box_b[1])
    iy2 = min(ay2, box_b[3])
    if iy2 > iy1:
        contact_y = 0.5 * (iy1 + iy2)
    else:
        # Fallback to midpoint of closest vertical boundary
        by_c = 0.5 * (box_b[1] + box_b[3])
        contact_y = float(np.clip(by_c, ay1, ay2))

    rel_y = (contact_y - ay1) / ah
    if rel_y < 0.22:
        return "head_face"
    if rel_y < 0.60:
        return "torso"
    return "lower_body"


@dataclass
class _TrackState:
    track_id: int
    box: BoxXYXY
    confidence: float
    age: int = 0
    history: list[tuple[int, BoxXYXY]] = field(default_factory=list)


class SimpleIoUTracker:
    """Lightweight Hungarian-matched IoU + proximity tracker."""

    def __init__(
        self,
        iou_threshold: float = 0.10,
        max_center_dist_norm: float = 1.25,
        max_age: int = 25,
    ) -> None:
        self.iou_threshold = iou_threshold
        self.max_center_dist_norm = max_center_dist_norm
        self.max_age = max_age
        self._next_id = 1
        self._tracks: dict[int, _TrackState] = {}

    def update(self, frame_idx: int, detections: list[Detection]) -> list[TrackedDetection]:
        """Match detections to existing tracks and return active tracked detections."""
        active_ids = list(self._tracks.keys())
        matched_tracks: set[int] = set()
        matched_dets: set[int] = set()
        results: list[TrackedDetection] = []

        if active_ids and detections:
            cost = np.full((len(active_ids), len(detections)), 1e6, dtype=np.float64)
            for ti, tid in enumerate(active_ids):
                tr = self._tracks[tid]
                tcx, tcy = _box_center(tr.box)
                th = _box_height(tr.box)
                for di, (dbox, _dconf) in enumerate(detections):
                    dcx, dcy = _box_center(dbox)
                    dh = _box_height(dbox)
                    scale_ratio = dh / max(1.0, th)
                    if scale_ratio < 0.50 or scale_ratio > 2.0:
                        continue
                    iou = compute_iou(tr.box, dbox)
                    dist_norm = float(np.hypot(dcx - tcx, dcy - tcy) / max(1.0, 0.5 * (th + dh)))
                    if iou >= self.iou_threshold or dist_norm <= self.max_center_dist_norm:
                        cost[ti, di] = (1.0 - iou) + 0.35 * dist_norm

            row_ind, col_ind = linear_sum_assignment(cost)
            for ti, di in zip(row_ind, col_ind):
                if cost[ti, di] >= 1e5:
                    continue
                tid = active_ids[ti]
                dbox, dconf = detections[di]
                tr = self._tracks[tid]
                tr.box = dbox
                tr.confidence = dconf
                tr.age = 0
                tr.history.append((frame_idx, dbox))
                matched_tracks.add(tid)
                matched_dets.add(di)
                results.append((tid, dbox, dconf))

        # Age unmatched tracks and prune stale ones
        for tid in active_ids:
            if tid not in matched_tracks:
                self._tracks[tid].age += 1
                if self._tracks[tid].age > self.max_age:
                    del self._tracks[tid]

        # Spawn new tracks for unmatched detections
        for di, (dbox, dconf) in enumerate(detections):
            if di in matched_dets:
                continue
            tid = self._next_id
            self._next_id += 1
            self._tracks[tid] = _TrackState(
                track_id=tid,
                box=dbox,
                confidence=dconf,
                age=0,
                history=[(frame_idx, dbox)],
            )
            results.append((tid, dbox, dconf))

        return results


def _pair_distance_norm(box_a: BoxXYXY, box_b: BoxXYXY) -> float:
    ax, ay = _box_center(box_a)
    bx, by = _box_center(box_b)
    mean_h = max(1.0, 0.5 * (_box_height(box_a) + _box_height(box_b)))
    return float(np.hypot(ax - bx, ay - by) / mean_h)


def _track_collapse_score(
    tracked_per_frame: list[list[TrackedDetection]],
    tid: int,
) -> float:
    """Estimate how strongly a track collapses/falls (drop, shrink, horizontal aspect shift)."""
    cys: list[float] = []
    hs: list[float] = []
    ars: list[float] = []
    for dets in tracked_per_frame:
        for dtid, box, _ in dets:
            if dtid == tid:
                _, cy = _box_center(box)
                w = max(1.0, box[2] - box[0])
                h = _box_height(box)
                cys.append(cy)
                hs.append(h)
                ars.append(w / h)
                break
    if len(cys) < 3:
        return 0.0
    base_h = max(1.0, float(np.median(hs[: max(1, len(hs) // 3)])))
    cy_drop = max(0.0, float(np.max(cys) - np.min(cys[: max(1, len(cys) // 2)]))) / base_h
    h_shrink = max(0.0, float(base_h - np.min(hs[len(hs) // 3 :]))) / base_h
    ar_flat = max(0.0, float(np.max(ars) - np.min(ars)))
    return float(np.clip(0.35 * cy_drop + 0.35 * h_shrink + 0.30 * min(1.5, ar_flat), 0.0, 1.5))


def _track_median_heights(
    tracked_per_frame: list[list[TrackedDetection]],
) -> dict[int, float]:
    """Compute representative upright box height (75th percentile) per track ID."""
    heights: dict[int, list[float]] = {}
    for dets in tracked_per_frame:
        for tid, box, _ in dets:
            heights.setdefault(tid, []).append(_box_height(box))
    return {tid: float(np.percentile(hs, 75)) for tid, hs in heights.items() if hs}


def _foreground_track_ids(
    tracked_per_frame: list[list[TrackedDetection]],
    min_rel_height: float = 0.45,
) -> set[int]:
    """Keep foreground athletes (ignoring small background crowd spectators)."""
    med_h = _track_median_heights(tracked_per_frame)
    if not med_h:
        return set()
    max_h = max(med_h.values())
    fg = {tid for tid, h in med_h.items() if h >= min_rel_height * max_h}
    return fg if len(fg) >= 2 else set(med_h.keys())


def _resolve_preferred_track_id(
    tracked_per_frame: list[list[TrackedDetection]],
    target_point_norm: tuple[float, float],
    frame_w: int,
    frame_h: int,
    allowed_tids: Optional[set[int]] = None,
) -> Optional[int]:
    """Find the allowed track closest to (or containing) the normalized (x, y) point."""
    tx = float(np.clip(target_point_norm[0], 0.0, 1.0)) * max(1.0, float(frame_w))
    ty = float(np.clip(target_point_norm[1], 0.0, 1.0)) * max(1.0, float(frame_h))
    candidates: dict[int, tuple[int, bool, float]] = {}
    for fidx, dets in enumerate(tracked_per_frame):
        for tid, box, _ in dets:
            if allowed_tids is not None and tid not in allowed_tids:
                continue
            if tid in candidates:
                continue
            x1, y1, x2, y2 = box
            contains = (x1 <= tx <= x2) and (y1 <= ty <= y2)
            cx, cy = _box_center(box)
            dist = float(np.hypot(cx - tx, cy - ty))
            candidates[tid] = (fidx, contains, dist)
    if not candidates:
        return None
    return min(
        candidates.keys(),
        key=lambda tid: (
            0 if candidates[tid][1] else 1,
            candidates[tid][2] + candidates[tid][0] * 1.5,
        ),
    )


def _select_primary_pair(
    tracked_per_frame: list[list[TrackedDetection]],
    frame_w: int = 1,
    frame_h: int = 1,
    target_point_norm: Optional[tuple[float, float]] = None,
    target_track_id: Optional[int] = None,
) -> tuple[Optional[tuple[int, int]], Optional[int]]:
    """Select the primary interacting foreground pair and optional preferred target track ID."""
    med_h = _track_median_heights(tracked_per_frame)
    fg_ids = _foreground_track_ids(tracked_per_frame, min_rel_height=0.45)

    preferred_tid: Optional[int] = target_track_id
    if preferred_tid is None and target_point_norm is not None:
        preferred_tid = _resolve_preferred_track_id(
            tracked_per_frame, target_point_norm, frame_w, frame_h, allowed_tids=fg_ids
        )

    def _collect_pairs(allowed: Optional[set[int]]) -> tuple[dict[tuple[int, int], float], dict[tuple[int, int], int], set[int]]:
        scores: dict[tuple[int, int], float] = {}
        cooccur: dict[tuple[int, int], int] = {}
        tids: set[int] = set()
        for dets in tracked_per_frame:
            n = len(dets)
            for i in range(n):
                tid_a, box_a, _ = dets[i]
                if allowed is not None and tid_a not in allowed:
                    continue
                tids.add(tid_a)
                for j in range(i + 1, n):
                    tid_b, box_b, _ = dets[j]
                    if allowed is not None and tid_b not in allowed:
                        continue
                    tids.add(tid_b)
                    pair = (min(tid_a, tid_b), max(tid_a, tid_b))
                    cooccur[pair] = cooccur.get(pair, 0) + 1
                    iou = compute_iou(box_a, box_b)
                    dist = _pair_distance_norm(box_a, box_b)
                    score = iou * 2.0 + max(0.0, 1.5 - dist)
                    if score > scores.get(pair, -1.0):
                        scores[pair] = score
        return scores, cooccur, tids

    pair_scores, pair_cooccur, track_ids = _collect_pairs(fg_ids)
    if not pair_scores:
        pair_scores, pair_cooccur, track_ids = _collect_pairs(None)
    if not pair_scores:
        return None, preferred_tid

    max_h = max(med_h.values(), default=1.0)
    max_co = max(pair_cooccur.values(), default=1)

    def _scale_longevity(p: tuple[int, int]) -> float:
        prominence = (med_h.get(p[0], 0.0) * med_h.get(p[1], 0.0)) / max(1.0, max_h * max_h)
        longevity = pair_cooccur.get(p, 1) / max(1, max_co)
        return 0.45 + 0.75 * prominence + 0.45 * longevity

    if preferred_tid is not None:
        hint_pairs = {p: s for p, s in pair_scores.items() if preferred_tid in p}
        if hint_pairs:
            return (
                max(hint_pairs, key=lambda p: hint_pairs[p] * _scale_longevity(p)),
                preferred_tid,
            )

    # Fall-aware + foreground scale/longevity weighting
    collapse_map = {tid: _track_collapse_score(tracked_per_frame, tid) for tid in track_ids}
    weighted_scores = {
        p: s
        * _scale_longevity(p)
        * (1.0 + 1.5 * max(collapse_map.get(p[0], 0.0), collapse_map.get(p[1], 0.0)))
        for p, s in pair_scores.items()
    }
    return max(weighted_scores, key=lambda p: weighted_scores[p]), preferred_tid


def _select_target_track(
    tracked_per_frame: list[list[TrackedDetection]],
    pair: tuple[int, int],
    contact_frame: int,
    preferred_tid: Optional[int] = None,
) -> int:
    """Pick the impacted/falling player from pair (preferred_tid or strongest fall/flatten)."""
    id_a, id_b = pair
    if preferred_tid in pair:
        return int(preferred_tid)

    def _fall_indicator(tid: int) -> tuple[float, int]:
        pre_cy: list[float] = []
        post_cy: list[float] = []
        pre_h: list[float] = []
        post_h: list[float] = []
        ars: list[float] = []
        count = 0
        for fidx, dets in enumerate(tracked_per_frame):
            for dtid, box, _ in dets:
                if dtid == tid:
                    count += 1
                    _, cy = _box_center(box)
                    w = max(1.0, box[2] - box[0])
                    h = _box_height(box)
                    ars.append(w / h)
                    if fidx <= contact_frame:
                        pre_cy.append(cy)
                        pre_h.append(h)
                    else:
                        post_cy.append(cy)
                        post_h.append(h)
                    break
        ar_shift = float(np.max(ars) - np.min(ars)) if len(ars) >= 2 else 0.0
        if pre_cy and post_cy:
            base_h = max(1.0, float(np.mean(pre_h[-min(5, len(pre_h)) :])))
            cy_drop = float(np.max(post_cy) - np.mean(pre_cy[-min(5, len(pre_cy)) :])) / base_h
            h_drop = float(base_h - np.min(post_h)) / base_h
            return (cy_drop + 0.6 * max(0.0, h_drop) + 0.8 * ar_shift, count)
        return (0.8 * ar_shift, count)

    return id_a if _fall_indicator(id_a) >= _fall_indicator(id_b) else id_b


def analyze_tracked_detections(
    tracked_per_frame: list[list[TrackedDetection]],
    fps: float,
    frame_w: int,
    frame_h: int,
    roi_pad_ratio: float = 0.35,
    target_point_norm: Optional[tuple[float, float]] = None,
    target_track_id: Optional[int] = None,
) -> tuple[list[FrameContact], float, ContactZone]:
    """Compute Track 1 FrameContact sequence, peak contact_timestamp_s, and contact_zone."""
    n_frames = len(tracked_per_frame)
    if n_frames == 0:
        return [], 0.0, "none"

    safe_fps = float(fps) if fps > 0.0 else 30.0
    pair, preferred_tid = _select_primary_pair(
        tracked_per_frame,
        frame_w=frame_w,
        frame_h=frame_h,
        target_point_norm=target_point_norm,
        target_track_id=target_track_id,
    )

    if pair is None:
        # Fallback: single or zero detected players -> still emit ROI if any player present
        frames: list[FrameContact] = []
        for idx, dets in enumerate(tracked_per_frame):
            roi: Optional[PlayerROI] = None
            if dets:
                tid, box, conf = max(dets, key=lambda d: d[2])
                roi = PlayerROI(
                    frame_idx=idx,
                    bbox_xyxy=box,
                    padded_bbox_xyxy=pad_bbox(box, frame_w, frame_h, roi_pad_ratio),
                    track_id=tid,
                    confidence=float(np.clip(conf, 0.0, 1.0)),
                )
            frames.append(
                FrameContact(
                    frame_idx=idx,
                    timestamp_s=round(idx / safe_fps, 6),
                    min_pair_distance_norm=2.5,
                    pair_iou=0.0,
                    closing_velocity_norm=0.0,
                    contact_score=0.0,
                    estimated_contact_zone="none",
                    target_roi=roi,
                )
            )
        return frames, 0.0, "none"

    id_a, id_b = pair
    dists = np.full(n_frames, np.nan, dtype=np.float64)
    ious = np.zeros(n_frames, dtype=np.float64)
    pair_boxes: list[Optional[tuple[BoxXYXY, BoxXYXY]]] = [None] * n_frames

    for idx, dets in enumerate(tracked_per_frame):
        by_id = {tid: (box, conf) for tid, box, conf in dets}
        if id_a in by_id and id_b in by_id:
            ba = by_id[id_a][0]
            bb = by_id[id_b][0]
            dists[idx] = _pair_distance_norm(ba, bb)
            ious[idx] = compute_iou(ba, bb)
            pair_boxes[idx] = (ba, bb)

    valid_idx = np.where(~np.isnan(dists))[0]
    if len(valid_idx) == 0:
        dists[:] = 2.5
    else:
        dists = np.interp(np.arange(n_frames), valid_idx, dists[valid_idx])

    dt = 1.0 / safe_fps
    raw_vel = -np.gradient(dists, dt) if n_frames >= 2 else np.zeros(n_frames)
    closing_vel = (
        gaussian_filter1d(raw_vel, sigma=1.0) if n_frames >= 3 else raw_vel
    )

    # Combine proximity, IoU, and positive pre-contact closing velocity
    proximity_term = np.clip(1.0 - (dists / 1.6), 0.0, 1.0)
    iou_term = np.clip(ious * 2.5, 0.0, 1.0)
    vel_term = np.clip(closing_vel / 2.5, 0.0, 1.0)
    raw_contact = np.clip(0.55 * proximity_term + 0.30 * iou_term + 0.15 * vel_term, 0.0, 1.0)

    # Attenuate contact score once either player has already collapsed flat (w/h > 1.15)
    # so initial physical impact beats someone walking past the fallen player later.
    upright_seen: set[int] = set()
    post_collapse_mask = np.ones(n_frames, dtype=np.float64)
    for idx, pboxes in enumerate(pair_boxes):
        if pboxes is None:
            continue
        ba, bb = pboxes
        ar_a = (ba[2] - ba[0]) / _box_height(ba)
        ar_b = (bb[2] - bb[0]) / _box_height(bb)
        if ar_a < 0.85:
            upright_seen.add(id_a)
        if ar_b < 0.85:
            upright_seen.add(id_b)
        if (id_a in upright_seen and ar_a > 1.15) or (id_b in upright_seen and ar_b > 1.15):
            post_collapse_mask[idx] = 0.45

    smoothed_contact = (
        gaussian_filter1d(raw_contact, sigma=1.2) if n_frames >= 3 else raw_contact
    )
    smoothed_contact = np.clip(smoothed_contact, 0.0, 1.0)

    peak_idx = int(np.argmax(smoothed_contact * post_collapse_mask))
    contact_timestamp_s = round(peak_idx / safe_fps, 6)

    target_id = _select_target_track(
        tracked_per_frame, pair, peak_idx, preferred_tid=preferred_tid
    )
    other_id = id_b if target_id == id_a else id_a

    # Build per-frame zones and padded target ROIs
    contact_frames: list[FrameContact] = []
    last_target_roi: Optional[PlayerROI] = None
    last_target_age = 999

    for idx, dets in enumerate(tracked_per_frame):
        by_id = {tid: (box, conf) for tid, box, conf in dets}
        zone: ContactZone = "none"
        if target_id in by_id and other_id in by_id:
            zone = estimate_contact_zone(
                by_id[target_id][0],
                by_id[other_id][0],
                float(ious[idx]),
                float(dists[idx]),
            )
        elif pair_boxes[idx] is not None:
            ba, bb = pair_boxes[idx]  # type: ignore[misc]
            zone = estimate_contact_zone(ba, bb, float(ious[idx]), float(dists[idx]))

        target_roi: Optional[PlayerROI] = None
        if target_id in by_id:
            tbox, tconf = by_id[target_id]
            eff_pad = roi_pad_ratio
            if other_id in by_id:
                obox = by_id[other_id][0]
                if compute_iou(pad_bbox(tbox, frame_w, frame_h, roi_pad_ratio), obox) > 0.25:
                    eff_pad = min(roi_pad_ratio, 0.18)
            target_roi = PlayerROI(
                frame_idx=idx,
                bbox_xyxy=tbox,
                padded_bbox_xyxy=pad_bbox(tbox, frame_w, frame_h, eff_pad),
                track_id=target_id,
                confidence=float(np.clip(tconf, 0.0, 1.0)),
            )
            last_target_roi = target_roi
            last_target_age = 0
        elif last_target_roi is not None and last_target_age < 15:
            last_target_age += 1
            target_roi = PlayerROI(
                frame_idx=idx,
                bbox_xyxy=last_target_roi.bbox_xyxy,
                padded_bbox_xyxy=last_target_roi.padded_bbox_xyxy,
                track_id=last_target_roi.track_id,
                confidence=max(0.1, round(last_target_roi.confidence * 0.8, 4)),
            )

        contact_frames.append(
            FrameContact(
                frame_idx=idx,
                timestamp_s=round(idx / safe_fps, 6),
                min_pair_distance_norm=round(float(max(0.0, dists[idx])), 6),
                pair_iou=round(float(np.clip(ious[idx], 0.0, 1.0)), 6),
                closing_velocity_norm=round(float(closing_vel[idx]), 6),
                contact_score=round(float(smoothed_contact[idx]), 6),
                estimated_contact_zone=zone,
                target_roi=target_roi,
            )
        )

    peak_zone = contact_frames[peak_idx].estimated_contact_zone
    if peak_zone == "none":
        # Check narrow window around peak contact
        lo = max(0, peak_idx - 2)
        hi = min(n_frames, peak_idx + 3)
        nearby = [fc.estimated_contact_zone for fc in contact_frames[lo:hi] if fc.estimated_contact_zone != "none"]
        if nearby:
            peak_zone = max(set(nearby), key=nearby.count)

    return contact_frames, contact_timestamp_s, peak_zone


def _build_yolo_detector(model_name: str, conf_threshold: float = 0.25) -> DetectorFn:
    from ultralytics import YOLO

    resolved = model_name
    if model_name == "assets/models/yolov8n.pt" and not Path(model_name).exists():
        resolved = "yolov8n.pt"
    model = YOLO(resolved)

    def _detect(frame_bgr: np.ndarray, _frame_idx: int) -> list[Detection]:
        results = model.predict(
            source=frame_bgr,
            classes=[0],
            conf=conf_threshold,
            verbose=False,
        )
        detections: list[Detection] = []
        if not results:
            return detections
        boxes = results[0].boxes
        if boxes is None or len(boxes) == 0:
            return detections
        xyxy = boxes.xyxy.cpu().numpy()
        confs = boxes.conf.cpu().numpy()
        for box, conf in zip(xyxy, confs):
            x1, y1, x2, y2 = float(box[0]), float(box[1]), float(box[2]), float(box[3])
            if x2 > x1 and y2 > y1:
                detections.append(((x1, y1, x2, y2), float(np.clip(conf, 0.0, 1.0))))
        return detections

    return _detect


def run_contact_track(
    video_path: str,
    model_name: str = "assets/models/yolov8n.pt",
    roi_pad_ratio: float = 0.35,
    detector: Optional[DetectorFn] = None,
    target_point_norm: Optional[tuple[float, float]] = None,
    target_track_id: Optional[int] = None,
) -> tuple[list[FrameContact], float, ContactZone]:
    """Run Track 1 (YOLOv8n person detection + IoU tracking + contact kinematics)."""
    path = Path(video_path)
    if not path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if fps <= 0.0:
            fps = 30.0
        frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

        detect_fn = detector if detector is not None else _build_yolo_detector(model_name)
        tracker = SimpleIoUTracker()
        tracked_per_frame: list[list[TrackedDetection]] = []

        frame_idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frame_w == 0 or frame_h == 0:
                frame_h, frame_w = frame.shape[:2]
            dets = detect_fn(frame, frame_idx)
            tracked = tracker.update(frame_idx, dets)
            tracked_per_frame.append(tracked)
            frame_idx += 1
    finally:
        cap.release()

    return analyze_tracked_detections(
        tracked_per_frame=tracked_per_frame,
        fps=fps,
        frame_w=frame_w,
        frame_h=frame_h,
        roi_pad_ratio=roi_pad_ratio,
        target_point_norm=target_point_norm,
        target_track_id=target_track_id,
    )
