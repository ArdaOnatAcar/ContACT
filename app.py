"""Streamlit 1-Day Demo Dashboard: 3-Track Football Foul & Dive Congruence.

Decision-support framing only (see AGENTS.md):
- Never "lie detection", "emotion recognition", or an automated "foul verdict".
- Strictly "Kinematic Contact + Body-Language Dive Cues + Quality-Gated Physical Pain Dynamics".
"""

from __future__ import annotations

from pathlib import Path
import re

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.fusion import compute_adaptive_weights
from src.mock_data import get_demo_presets, load_case_report
from src.pipeline import run_pipeline
from src.schemas import CaseReport


def get_active_weights(report: CaseReport) -> dict[str, float]:
    """Return active late-fusion weights per track based on operating regime."""
    w = compute_adaptive_weights(
        operating_regime=report.operating_regime,
        pose_coverage_ratio=report.track2_body_dive.pose_coverage_ratio,
    )
    return {
        "Track 1: Contact Kinematics": w["track1"],
        "Track 2: Body-Language Dive Cues": w["track2"],
        "Track 3: Facial Pain Dynamics": w["track3"],
    }


def build_timeline_figure(report: CaseReport) -> go.Figure:
    """Build synchronized 3-panel Plotly timeline for Tracks 1, 2, and 3."""
    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=(
            "Track 1 & 2: Contact Score & Body-Language Dive Cues",
            "Track 3: Effort-Adjusted Delta-PSPI (Shaded = Facial Gate Open)",
            "Track 3: Mouth Opening Aspect Ratio (MAR)",
        ),
    )

    if report.contact_frames:
        fig.add_trace(
            go.Scatter(
                x=[f.timestamp_s for f in report.contact_frames],
                y=[f.contact_score for f in report.contact_frames],
                name="Contact Score",
                line=dict(color="#1f77b4", width=2.2),
            ),
            row=1,
            col=1,
        )

    if report.body_dive_frames:
        fig.add_trace(
            go.Scatter(
                x=[f.timestamp_s for f in report.body_dive_frames],
                y=[f.frame_dive_cue_score for f in report.body_dive_frames],
                name="Body Dive Cue",
                line=dict(color="#ff7f0e", width=2.2),
            ),
            row=1,
            col=1,
        )

    if report.facial_pain_frames:
        fig.add_trace(
            go.Scatter(
                x=[f.timestamp_s for f in report.facial_pain_frames],
                y=[f.pspi_effort_adjusted for f in report.facial_pain_frames],
                name="Delta-PSPI",
                line=dict(color="#2ca02c", width=2.2),
                connectgaps=False,
            ),
            row=2,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=[f.timestamp_s for f in report.facial_pain_frames],
                y=[f.mouth_open_mar for f in report.facial_pain_frames],
                name="Mouth MAR",
                line=dict(color="#9467bd", width=2.0),
                connectgaps=False,
            ),
            row=3,
            col=1,
        )

    # Shaded green band where Facial Optical Quality Gate is OPEN
    open_start: float | None = None
    open_end: float | None = None
    for gf in report.quality_gate_frames:
        if gf.gate_open:
            if open_start is None:
                open_start = gf.timestamp_s
            open_end = gf.timestamp_s
        elif open_start is not None and open_end is not None:
            for r in (2, 3):
                fig.add_vrect(
                    x0=open_start,
                    x1=open_end,
                    fillcolor="rgba(44, 160, 44, 0.14)",
                    line_width=0,
                    row=r,
                    col=1,
                )
            open_start = None
            open_end = None
    if open_start is not None and open_end is not None:
        for r in (2, 3):
            fig.add_vrect(
                x0=open_start,
                x1=open_end,
                fillcolor="rgba(44, 160, 44, 0.14)",
                line_width=0,
                row=r,
                col=1,
            )

    # Vertical markers for contact and fall onset timestamps
    fig.add_vline(
        x=report.contact_timestamp_s,
        line_dash="dash",
        line_color="#d62728",
        annotation_text="Contact",
        annotation_position="top left",
    )
    if report.track2_body_dive.fall_onset_timestamp_s is not None:
        fig.add_vline(
            x=report.track2_body_dive.fall_onset_timestamp_s,
            line_dash="dot",
            line_color="#ff9800",
            annotation_text="Fall Onset",
            annotation_position="top right",
        )

    fig.update_layout(
        height=600,
        margin=dict(l=40, r=20, t=50, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        hovermode="x unified",
    )
    fig.update_xaxes(title_text="Time (s)", row=3, col=1)
    fig.update_yaxes(range=[0, 1.05], row=1, col=1)
    return fig


def build_body_dive_breakdown_figure(report: CaseReport) -> go.Figure:
    """Build horizontal bar chart of the 4 Morris & Lewis cues + Protective Reflex Deficit."""
    s = report.track2_body_dive
    labels = [
        "Protective Reflex Deficit",
        "Contact-Clutch Mismatch",
        "Ballistic Exaggeration",
        "Temporal Discontinuity",
        "Archer's Bow Score",
    ]
    values = [
        s.protective_reflex_deficit_score,
        s.contact_clutch_mismatch_score,
        s.ballistic_exaggeration_score,
        s.temporal_discontinuity_score,
        s.peak_archers_bow_score,
    ]
    colors = ["#d62728" if v >= 0.6 else ("#ff9800" if v >= 0.35 else "#2ca02c") for v in values]

    fig = go.Figure(
        go.Bar(
            x=values,
            y=labels,
            orientation="h",
            marker_color=colors,
            text=[f"{v:.2f}" for v in values],
            textposition="auto",
        )
    )
    fig.update_layout(
        title="Track 2: Morris & Lewis (2010) Body-Language Review Cues",
        height=290,
        margin=dict(l=20, r=20, t=45, b=30),
        xaxis=dict(range=[0, 1.0], title="Normalized Cue Intensity [0, 1]"),
    )
    return fig


def render_dashboard() -> None:
    """Render the full Streamlit decision-support dashboard."""
    import streamlit as st

    st.set_page_config(
        page_title="ContACT — 3-Track Decision Support Demo",
        layout="wide",
    )

    st.title("ContACT: 3-Track Multimodal Contact, Body-Language & Pain Dynamics")
    st.info(
        "**Decision-Support Compliance Banner**  |  "
        "**IFAB Law 12:** Pain ≠ Foul  •  "
        "**Morris & Lewis (2010):** Body-language cues are **review prompts / kinematic anomaly indicators**, "
        "NOT proof of deceptive intent  •  "
        "**EU AI Act Recital 18:** Physical kinematic & pain dynamics only — "
        "no emotion recognition, no lie detection, no face recognition, and no cropped face image storage."
    )

    presets = get_demo_presets()
    overlay_video_path: Path | None = None
    json_files = sorted(Path("outputs").glob("**/report.json")) if Path("outputs").exists() else []
    default_mode_idx = 1 if json_files else 0
    with st.sidebar:
        st.header("Case Controls")
        source_mode = st.radio(
            "Data Source",
            ["Load Precomputed Demo", "Load Generated Output (outputs/)", "Upload Clip"],
            index=default_mode_idx,
        )
        selected_report: CaseReport | None = None

        if source_mode == "Load Precomputed Demo":
            preset_name = st.selectbox("Select Demo Preset", list(presets.keys()))
            selected_report = presets[preset_name]
        elif source_mode == "Load Generated Output (outputs/)":
            if json_files:
                label_map = {
                    f"{p.parent.name} ({p.name})": p for p in json_files
                }
                # Prefer real_wide_match first if present
                ordered_labels = sorted(
                    label_map.keys(),
                    key=lambda k: (0 if k.startswith("real_") else 1, k),
                )
                chosen_label = st.selectbox("Available Reports", ordered_labels)
                chosen_path = label_map[chosen_label]
                selected_report = load_case_report(chosen_path)
                sibling_overlay = chosen_path.parent / "overlay.mp4"
                if sibling_overlay.exists():
                    overlay_video_path = sibling_overlay
            else:
                st.warning("No generated reports found in `outputs/`. Showing default preset.")
                selected_report = next(iter(presets.values()))
        else:
            pose_choice = st.selectbox("Pose Model", ["lite", "full"], index=0)
            uploaded = st.file_uploader("Upload Football Clip (MP4/MOV/AVI)", type=["mp4", "mov", "avi"])
            if uploaded is not None and st.button("Run 3-Track Analysis", type="primary"):
                safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(uploaded.name).stem).strip("_") or "clip"
                out_dir = Path("outputs") / f"uploaded_{safe_stem}"
                out_dir.mkdir(parents=True, exist_ok=True)
                input_path = out_dir / f"input{Path(uploaded.name).suffix or '.mp4'}"
                input_path.write_bytes(uploaded.getvalue())
                try:
                    with st.spinner("Running 3-Track Contact, Body-Dive & Facial Quality Gate pipeline..."):
                        rep, _rep_path, ov_path = run_pipeline(
                            input_video=input_path,
                            output_dir=out_dir,
                            pose_model=pose_choice,  # type: ignore[arg-type]
                            render_overlay=True,
                        )
                    st.session_state["uploaded_report_json"] = rep.model_dump_json()
                    st.session_state["uploaded_overlay_path"] = str(ov_path) if ov_path else None
                    st.success(f"Analysis complete! Saved to `{out_dir}`.")
                except Exception as exc:
                    st.error(f"Pipeline error: {exc}. Falling back to precomputed demo preset.")

            cached_json = st.session_state.get("uploaded_report_json")
            if cached_json:
                selected_report = CaseReport.model_validate_json(cached_json)
                cached_ov = st.session_state.get("uploaded_overlay_path")
                if cached_ov and Path(cached_ov).exists():
                    overlay_video_path = Path(cached_ov)
            else:
                st.info("Upload a clip and click **Run 3-Track Analysis**, or previewing default preset below.")
                selected_report = next(iter(presets.values()))

    assert selected_report is not None
    report = selected_report

    left_col, right_col = st.columns([1.0, 1.35], gap="large")

    with left_col:
        st.subheader("Clip & Operating Regime")
        display_video = overlay_video_path if overlay_video_path is not None else Path(report.clip_metadata.video_path)
        if display_video.exists():
            st.video(str(display_video))
            if overlay_video_path is not None:
                st.caption(f"Showing annotated overlay: `{overlay_video_path}`")
        else:
            st.caption(f"Demo preview (video asset not present at `{report.clip_metadata.video_path}`).")

        if report.operating_regime == "wide_angle_biomech_only":
            st.warning("**ACTIVE REGIME:** WIDE-ANGLE — CONTACT + BODY DIVE (Track 3 Weight = 0.0)")
        else:
            st.success("**ACTIVE REGIME:** CLOSE-UP — FULL 3-TRACK MULTIMODAL")

        gate_pct = report.gate_open_ratio * 100.0
        if report.gate_open_ratio >= 0.15 and report.track3_facial_score is not None:
            st.success(f"**FACIAL OPTICAL QUALITY GATE:** GREEN / OPEN ({gate_pct:.0f}% frames pass)")
        else:
            st.error(f"**FACIAL OPTICAL QUALITY GATE:** RED / CLOSED ({gate_pct:.0f}% frames pass)")

        st.markdown("#### RefCam Optical Feasibility Reference")
        st.table(
            {
                "Camera Distance": ["12 m (Wide Broadcast)", "5 m (Mid Touchline)", "1.5 m (RefCam Close)", "ISO Replay Close-Up"],
                "Est. Face Height": ["~22 px", "~48 px", "~82 px (Warn)", ">= 120 px"],
                "Gate Status": ["FAIL (Closed)", "POOR (Closed)", "MARGINAL (Closed)", "VIABLE (Open)"],
            }
        )

        st.markdown("#### Clip Metadata")
        st.json(
            {
                "fps": report.clip_metadata.fps,
                "frames": report.clip_metadata.frame_count,
                "resolution": f"{report.clip_metadata.width}x{report.clip_metadata.height}",
                "contact_timestamp_s": report.contact_timestamp_s,
                "contact_zone": report.contact_zone,
                "pose_coverage_ratio": report.track2_body_dive.pose_coverage_ratio,
            }
        )

    with right_col:
        st.plotly_chart(build_timeline_figure(report), use_container_width=True)
        st.plotly_chart(build_body_dive_breakdown_figure(report), use_container_width=True)

        st.subheader("Interpretable Congruence Decision Card")
        weights = get_active_weights(report)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Fused Review Score", f"{report.fused_simulation_risk_score:.2f}")
        m2.metric("Track 1 (Contact)", f"{report.track1_contact_score:.2f}", f"w={weights['Track 1: Contact Kinematics']:.2f}")
        m3.metric("Track 2 (Body Dive)", f"{report.track2_body_dive.overall_body_dive_score:.2f}", f"w={weights['Track 2: Body-Language Dive Cues']:.2f}")
        t3_val = f"{report.track3_facial_score:.2f}" if report.track3_facial_score is not None else "GATED"
        m4.metric("Track 3 (Facial)", t3_val, f"w={weights['Track 3: Facial Pain Dynamics']:.2f}")

        st.markdown(f"**Congruence Assessment:** {report.congruence_label}")
        st.markdown("**Explanation Flags (Review Prompts):**")
        for flag in report.explanation_flags:
            st.markdown(f"- {flag}")


if __name__ == "__main__":
    render_dashboard()
