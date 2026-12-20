"""Strict Pydantic v2 data contracts for the 3-Track Football Foul & Dive Demo.

Scientific guardrails (see AGENTS.md):
- Outputs are framed strictly as Kinematic Contact + Body-Language Dive Cues +
  Quality-Gated Physical Pain Dynamics (Decision Support).
- No face recognition or raw cropped face image persistence.
- Excluded dead MediaPipe ARKit blendshapes: cheekPuff, tongueOut, jawForward, jawRight.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal, Optional, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ContactZone = Literal["lower_body", "torso", "head_face", "none"]
ClutchedZone = Literal["head_face", "torso", "lower_body", "none"]
OperatingRegime = Literal["wide_angle_biomech_only", "closeup_multimodal_3track"]
AUBackendName = Literal["mediapipe_proxy", "libreface"]

DEFAULT_AU_BACKEND: AUBackendName = "mediapipe_proxy"
DEAD_MEDIAPIPE_BLENDSHAPES: frozenset[str] = frozenset(
    {"cheekPuff", "tongueOut", "jawForward", "jawRight"}
)

MEDIAPIPE_POSE_LANDMARK_COUNT = 33
POSE_VISIBILITY_THRESHOLD = 0.5
FACIAL_MIN_HEIGHT_PX = 100.0
FACIAL_WARN_HEIGHT_PX = 60.0
FACIAL_MAX_ABS_YAW_DEG = 25.0
FACIAL_MAX_ABS_ROLL_DEG = 15.0
MIN_CONTIGUOUS_OPEN_FRAMES = 10


def _validate_xyxy(box: tuple[float, float, float, float], label: str) -> tuple[float, float, float, float]:
    x1, y1, x2, y2 = box
    if x2 < x1:
        raise ValueError(f"{label} invalid x bounds: x2 ({x2}) < x1 ({x1})")
    if y2 < y1:
        raise ValueError(f"{label} invalid y bounds: y2 ({y2}) < y1 ({y1})")
    return box


class FacialAUScores(BaseModel):
    """Subset of Facial Action Units used to compute PSPI."""

    model_config = ConfigDict(extra="forbid")

    au4: float = Field(ge=0.0, description="Brow lowerer")
    au6: float = Field(ge=0.0, description="Cheek raiser")
    au7: float = Field(ge=0.0, description="Lid tightener")
    au9: float = Field(ge=0.0, description="Nose wrinkler")
    au10: float = Field(ge=0.0, description="Upper lip raiser")
    au43: float = Field(ge=0.0, description="Eyes closed / blink")
    backend_name: AUBackendName


@runtime_checkable
class AUBackend(Protocol):
    """Pluggable interface for Track 3 Facial Action Unit extraction."""

    name: AUBackendName

    def is_available(self) -> bool:
        """Return True if this backend can execute in the current environment."""
        ...

    def extract_aus(
        self,
        frame_bgr: Any,
        blendshapes: Optional[dict[str, float]] = None,
    ) -> FacialAUScores:
        """Extract PSPI-relevant Action Unit scores for a single frame."""
        ...


class PlayerROI(BaseModel):
    """Target-player bounding box and padded ROI produced by Track 1."""

    model_config = ConfigDict(extra="forbid")

    frame_idx: int = Field(ge=0)
    bbox_xyxy: tuple[float, float, float, float]
    padded_bbox_xyxy: tuple[float, float, float, float]
    track_id: int
    confidence: float = Field(ge=0.0, le=1.0)

    @field_validator("bbox_xyxy")
    @classmethod
    def _check_bbox(cls, v: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        return _validate_xyxy(v, "bbox_xyxy")

    @field_validator("padded_bbox_xyxy")
    @classmethod
    def _check_padded_bbox(cls, v: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        return _validate_xyxy(v, "padded_bbox_xyxy")


class FrameContact(BaseModel):
    """Track 1 per-frame contact & approach kinematics output."""

    model_config = ConfigDict(extra="forbid")

    frame_idx: int = Field(ge=0)
    timestamp_s: float = Field(ge=0.0)
    min_pair_distance_norm: float = Field(ge=0.0)
    pair_iou: float = Field(ge=0.0, le=1.0)
    closing_velocity_norm: float
    contact_score: float = Field(ge=0.0, le=1.0)
    estimated_contact_zone: ContactZone
    target_roi: Optional[PlayerROI] = None


class FrameBodyDive(BaseModel):
    """Track 2 per-frame Morris & Lewis (2010) body-language dive cue output."""

    model_config = ConfigDict(extra="forbid")

    frame_idx: int = Field(ge=0)
    timestamp_s: float = Field(ge=0.0)
    pose_visibility: float = Field(ge=0.0, le=1.0)
    archers_bow_score: float = Field(ge=0.0, le=1.0)
    torso_arch_deg: float
    arms_raised_nonprotective: bool
    bilateral_knee_flex_deg: float = Field(ge=0.0, le=180.0)
    hip_vertical_vel: float
    clutched_zone: ClutchedZone
    contact_clutch_mismatch: bool
    frame_dive_cue_score: float = Field(ge=0.0, le=1.0)
    landmarks_2d_fullframe: Optional[list[tuple[float, float, float]]] = None

    @field_validator("landmarks_2d_fullframe")
    @classmethod
    def _check_landmarks_count(
        cls, v: Optional[list[tuple[float, float, float]]]
    ) -> Optional[list[tuple[float, float, float]]]:
        if v is not None and len(v) != MEDIAPIPE_POSE_LANDMARK_COUNT:
            raise ValueError(
                f"landmarks_2d_fullframe must have exactly {MEDIAPIPE_POSE_LANDMARK_COUNT} landmarks, got {len(v)}"
            )
        return v


class BodyDiveSummary(BaseModel):
    """Track 2 clip-level aggregated body-language dive summary."""

    model_config = ConfigDict(extra="forbid")

    fall_onset_timestamp_s: Optional[float] = Field(default=None, ge=0.0)
    contact_to_fall_latency_s: Optional[float] = None
    temporal_discontinuity_score: float = Field(ge=0.0, le=1.0)
    ballistic_exaggeration_score: float = Field(ge=0.0, le=1.0)
    peak_archers_bow_score: float = Field(ge=0.0, le=1.0)
    contact_clutch_mismatch_score: float = Field(ge=0.0, le=1.0)
    protective_reflex_deficit_score: float = Field(ge=0.0, le=1.0)
    pose_coverage_ratio: float = Field(ge=0.0, le=1.0)
    overall_body_dive_score: float = Field(ge=0.0, le=1.0)


class FrameQualityGate(BaseModel):
    """Track 3 per-frame facial optical quality gate result."""

    model_config = ConfigDict(extra="forbid")

    frame_idx: int = Field(ge=0)
    timestamp_s: float = Field(ge=0.0)
    face_height_px: float = Field(ge=0.0)
    yaw_deg: Optional[float] = None
    pitch_deg: Optional[float] = None
    roll_deg: Optional[float] = None
    blur_score: float = Field(ge=0.0)
    gate_open: bool
    reject_reason: Optional[str] = None

    @model_validator(mode="after")
    def _check_gate_reason(self) -> "FrameQualityGate":
        if not self.gate_open:
            if not self.reject_reason or not self.reject_reason.strip():
                raise ValueError("reject_reason must be a non-empty string when gate_open is False")
        elif self.reject_reason is not None:
            self.reject_reason = None
        return self


class FrameFacialPain(BaseModel):
    """Track 3 per-frame facial pain dynamics output (effort-adjusted PSPI & MAR)."""

    model_config = ConfigDict(extra="forbid")

    frame_idx: int = Field(ge=0)
    timestamp_s: float = Field(ge=0.0)
    au_backend: AUBackendName
    pspi_raw: Optional[float] = Field(default=None, ge=0.0)
    pspi_effort_adjusted: Optional[float] = None
    mouth_open_mar: Optional[float] = Field(default=None, ge=0.0)
    mouth_regularity_index: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class ClipMetadata(BaseModel):
    """Metadata describing the analyzed football video clip."""

    model_config = ConfigDict(extra="allow")

    video_path: str
    fps: float = Field(gt=0.0)
    frame_count: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    duration_s: float = Field(ge=0.0)


class CaseReport(BaseModel):
    """Top-level decision-support report fusing Tracks 1, 2, and 3."""

    model_config = ConfigDict(extra="forbid")

    clip_metadata: ClipMetadata
    contact_timestamp_s: float = Field(ge=0.0)
    contact_zone: ContactZone
    operating_regime: OperatingRegime
    track1_contact_score: float = Field(ge=0.0, le=1.0)
    track2_body_dive: BodyDiveSummary
    track3_facial_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    gate_open_ratio: float = Field(ge=0.0, le=1.0)
    fused_simulation_risk_score: float = Field(ge=0.0, le=1.0)
    congruence_label: str
    explanation_flags: list[str] = Field(default_factory=list)
    contact_frames: list[FrameContact] = Field(default_factory=list)
    body_dive_frames: list[FrameBodyDive] = Field(default_factory=list)
    quality_gate_frames: list[FrameQualityGate] = Field(default_factory=list)
    facial_pain_frames: list[FrameFacialPain] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_regime_facial_consistency(self) -> "CaseReport":
        if self.operating_regime == "wide_angle_biomech_only" and self.track3_facial_score is not None:
            raise ValueError(
                "track3_facial_score must be None when operating_regime is 'wide_angle_biomech_only'"
            )
        return self

    def to_json_file(self, path: str | Path) -> Path:
        """Serialize this report to a UTF-8 JSON file."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.model_dump_json(indent=2), encoding="utf-8")
        return target

    @classmethod
    def from_json_file(cls, path: str | Path) -> "CaseReport":
        """Load and validate a CaseReport from a JSON file."""
        source = Path(path)
        return cls.model_validate_json(source.read_text(encoding="utf-8"))
