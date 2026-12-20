"""Adaptive 3-Track Late Fusion (Decision Support Only).

Scientific guardrails (see AGENTS.md):
- Never frame outputs as "lie detection", "emotion recognition", or an automated "foul verdict".
- If Facial Optical Quality Gate is CLOSED (gate_open_ratio < 0.15 or no >= 10 contiguous
  open frames), facial weight MUST be 0.0 and weights shift 100% to Track 1 + Track 2.
"""

from __future__ import annotations

from collections import Counter
from typing import Optional, Sequence

import numpy as np

from src.face_pain import find_contiguous_open_windows
from src.schemas import (
    MIN_CONTIGUOUS_OPEN_FRAMES,
    BodyDiveSummary,
    CaseReport,
    ClipMetadata,
    ContactZone,
    FrameBodyDive,
    FrameContact,
    FrameFacialPain,
    FrameQualityGate,
    OperatingRegime,
)

MIN_GATE_OPEN_RATIO = 0.15


def compute_adaptive_weights(
    operating_regime: OperatingRegime,
    pose_coverage_ratio: float = 1.0,
) -> dict[str, float]:
    """Compute normalized late-fusion weights for Track 1, Track 2, and Track 3."""
    cov = float(np.clip(pose_coverage_ratio, 0.20, 1.0))

    if operating_regime == "wide_angle_biomech_only":
        w1 = 0.45
        w2 = 0.55 * cov
        total = w1 + w2
        return {
            "track1": round(w1 / total, 6),
            "track2": round(w2 / total, 6),
            "track3": 0.0,
        }

    w1 = 0.35
    w2 = 0.40 * cov
    w3 = 0.25
    total = w1 + w2 + w3
    return {
        "track1": round(w1 / total, 6),
        "track2": round(w2 / total, 6),
        "track3": round(w3 / total, 6),
    }


def _primary_clutched_zone(
    body_dive_frames: Sequence[FrameBodyDive],
    contact_timestamp_s: float,
) -> str:
    post = [
        f.clutched_zone
        for f in body_dive_frames
        if f.timestamp_s >= contact_timestamp_s - 0.05 and f.clutched_zone != "none"
    ]
    if not post:
        return "none"
    return Counter(post).most_common(1)[0][0]


def fuse_tracks(
    clip_metadata: ClipMetadata,
    contact_frames: list[FrameContact],
    contact_timestamp_s: float,
    contact_zone: ContactZone,
    body_dive_frames: list[FrameBodyDive],
    body_dive_summary: BodyDiveSummary,
    quality_gate_frames: list[FrameQualityGate],
    facial_pain_frames: list[FrameFacialPain],
    track3_facial_score: Optional[float],
    gate_open_ratio: float,
) -> CaseReport:
    """Fuse Track 1 (Contact), Track 2 (Body-Language Dive), and Track 3 (Facial Pain)."""
    track1_contact_score = float(
        np.clip(max((fc.contact_score for fc in contact_frames), default=0.0), 0.0, 1.0)
    )
    safe_gate_ratio = float(np.clip(gate_open_ratio, 0.0, 1.0))
    contiguous_windows = find_contiguous_open_windows(
        quality_gate_frames, MIN_CONTIGUOUS_OPEN_FRAMES
    )

    explanation_flags: list[str] = []
    if safe_gate_ratio < MIN_GATE_OPEN_RATIO or not contiguous_windows or track3_facial_score is None:
        operating_regime: OperatingRegime = "wide_angle_biomech_only"
        effective_track3: Optional[float] = None
        explanation_flags.append(
            "Facial Track Disabled — Optical Quality Gate Closed; relying on Contact + Body-Language Dive"
        )
    else:
        operating_regime = "closeup_multimodal_3track"
        effective_track3 = float(np.clip(track3_facial_score, 0.0, 1.0))

    weights = compute_adaptive_weights(
        operating_regime=operating_regime,
        pose_coverage_ratio=body_dive_summary.pose_coverage_ratio,
    )

    # Weak/absent contact increases review score; strong contact lowers it
    track1_risk = 1.0 - track1_contact_score
    track2_score = float(np.clip(body_dive_summary.overall_body_dive_score, 0.0, 1.0))
    fused = (
        weights["track1"] * track1_risk
        + weights["track2"] * track2_score
        + weights["track3"] * (effective_track3 if effective_track3 is not None else 0.0)
    )
    fused = float(np.clip(fused, 0.0, 1.0))

    # Build human-readable review prompt flags
    clutched_zone = _primary_clutched_zone(body_dive_frames, contact_timestamp_s)
    high_bow = body_dive_summary.peak_archers_bow_score >= 0.55
    high_mismatch = body_dive_summary.contact_clutch_mismatch_score >= 0.45

    if high_bow and high_mismatch:
        explanation_flags.append(
            f"High Archer's Bow + Contact-Clutch Mismatch ({contact_zone} Contact -> {clutched_zone} Clutch)"
        )
    elif high_bow:
        explanation_flags.append(
            f"Elevated Archer's Bow Posture (Peak {body_dive_summary.peak_archers_bow_score:.2f})"
        )
    elif high_mismatch:
        explanation_flags.append(
            f"Contact-Clutch Spatial Mismatch ({contact_zone} Contact -> {clutched_zone} Clutch)"
        )

    latency = body_dive_summary.contact_to_fall_latency_s
    if latency is not None:
        if 0.25 <= latency <= 1.20:
            explanation_flags.append(f"Delayed Collapse (+{latency:.2f}s post-contact)")
        elif latency < -0.10:
            explanation_flags.append(f"Pre-emptive Collapse ({latency:.2f}s before contact)")

    if body_dive_summary.protective_reflex_deficit_score >= 0.60:
        explanation_flags.append("Protective Fall Reflex Deficit (Elevated Non-Protective Arms)")
    if body_dive_summary.ballistic_exaggeration_score >= 0.55:
        explanation_flags.append("Ballistic Exaggeration / Unnatural Post-Contact Lift")

    has_pain_spike = False
    if operating_regime == "closeup_multimodal_3track":
        reg_vals = [
            pf.mouth_regularity_index
            for pf, gf in zip(facial_pain_frames, quality_gate_frames)
            if gf.gate_open and pf.mouth_regularity_index is not None
        ]
        if reg_vals and float(np.mean(reg_vals)) >= 0.65:
            explanation_flags.append("Over-regular Mouth Opening Pattern")

        post_deltas = [
            pf.pspi_effort_adjusted
            for pf, gf in zip(facial_pain_frames, quality_gate_frames)
            if gf.gate_open
            and pf.pspi_effort_adjusted is not None
            and pf.timestamp_s >= contact_timestamp_s
        ]
        if post_deltas and float(np.max(post_deltas)) >= 2.5:
            has_pain_spike = True
            if fused < 0.40:
                explanation_flags.append(
                    "Consistent Contact + Natural Fall Reflex + Effort-Adjusted Pain Spike"
                )

    anomaly_flags = [
        f
        for f in explanation_flags
        if not f.startswith("Facial Track Disabled") and not f.startswith("Consistent Contact")
    ]
    if not anomaly_flags and fused < 0.40 and not has_pain_spike:
        explanation_flags.append("Consistent Contact + Natural Fall Reflex")

    # Congruence label (strictly decision-support framing)
    if fused >= 0.62:
        congruence_label = "Review Prompt: High Cross-Modal Incongruence (Elevated Dive Cues)"
    elif fused >= 0.38:
        congruence_label = "Review Prompt: Moderate / Ambiguous Kinematic Signals"
    elif operating_regime == "closeup_multimodal_3track" and has_pain_spike:
        congruence_label = "Consistent Contact + Natural Fall Reflex + Effort-Adjusted Pain Spike"
    else:
        congruence_label = "Consistent Contact + Natural Fall Reflex (Low Dive Anomaly)"

    return CaseReport(
        clip_metadata=clip_metadata,
        contact_timestamp_s=round(max(0.0, float(contact_timestamp_s)), 6),
        contact_zone=contact_zone,
        operating_regime=operating_regime,
        track1_contact_score=round(track1_contact_score, 6),
        track2_body_dive=body_dive_summary,
        track3_facial_score=round(effective_track3, 6) if effective_track3 is not None else None,
        gate_open_ratio=round(safe_gate_ratio, 6),
        fused_simulation_risk_score=round(fused, 6),
        congruence_label=congruence_label,
        explanation_flags=explanation_flags,
        contact_frames=contact_frames,
        body_dive_frames=body_dive_frames,
        quality_gate_frames=quality_gate_frames,
        facial_pain_frames=facial_pain_frames,
    )
