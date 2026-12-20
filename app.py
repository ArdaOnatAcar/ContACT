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
from src.mock_data import (
    DEMO_CASE_GROUND_TRUTH,
    build_plain_language_verdict,
    get_demo_presets,
    load_case_report,
)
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
    """Render the visual, plain-language Streamlit decision-support dashboard."""
    import streamlit as st

    st.set_page_config(
        page_title="ContACT — 3-Track Football Decision Support Demo",
        layout="wide",
    )

    st.title("ContACT: Gerçek Maç Pozisyonu vs. AI Karar Destek Analizi")
    st.caption(
        "**IFAB Law 12:** Acı ≠ Faul  •  "
        "**Morris & Lewis (2010):** Vücut dili göstergeleri yalnızca inceleme uyarısıdır (niyet kanıtı değildir)  •  "
        "**EU AI Act Recital 18:** Yalnızca fiziksel kinematik ve acı dinamikleri; duygu okuma, yalan tespiti veya yüz tanıma yoktur."
    )

    presets = get_demo_presets()
    overlay_video_path: Path | None = None
    report_dir: Path | None = None
    case_key: str | None = None

    json_files = sorted(Path("outputs").glob("**/report.json")) if Path("outputs").exists() else []
    default_mode_idx = 1 if json_files else 0
    priority_order = [
        "body_impact_face_pain",
        "football_impact_face_closeup",
        "bellingham_replay",
        "real_closeup_face",
        "soccernet_a3_closeup",
        "soccernet_a0_closeup",
        "bellingham_wide",
        "real_wide_match",
        "demo_case",
    ]

    with st.sidebar:
        st.header("Pozisyon Seçimi")
        source_mode = st.radio(
            "Veri Kaynağı",
            ["Hazır Demo Senaryosu", "Gerçek Analiz Çıktısı (outputs/)", "Kendi Klibini Yükle"],
            index=default_mode_idx,
        )
        selected_report: CaseReport | None = None

        if source_mode == "Hazır Demo Senaryosu":
            preset_name = st.selectbox("Senaryo Seç", list(presets.keys()))
            selected_report = presets[preset_name]
            case_key = preset_name
        elif source_mode == "Gerçek Analiz Çıktısı (outputs/)":
            if json_files:
                label_map: dict[str, tuple[str, Path]] = {}
                for p in json_files:
                    folder = p.parent.name
                    gt = DEMO_CASE_GROUND_TRUTH.get(folder)
                    label = gt["title"] if gt else folder
                    label_map[label] = (folder, p)

                ordered_labels = sorted(
                    label_map.keys(),
                    key=lambda lbl: (
                        priority_order.index(label_map[lbl][0])
                        if label_map[lbl][0] in priority_order
                        else 99,
                        lbl,
                    ),
                )
                chosen_label = st.selectbox("Kayıtlı Maç Pozisyonları", ordered_labels)
                case_key, chosen_path = label_map[chosen_label]
                selected_report = load_case_report(chosen_path)
                report_dir = chosen_path.parent
                sibling_overlay = report_dir / "overlay.mp4"
                if sibling_overlay.exists():
                    overlay_video_path = sibling_overlay
            else:
                st.warning("`outputs/` altında henüz analiz çıktısı yok. Varsayılan demo gösteriliyor.")
                selected_report = next(iter(presets.values()))
        else:
            pose_choice = st.selectbox("Poz Modeli", ["full", "lite"], index=0)
            replay_speed = st.slider("Ağır Çekim Hızı (1.0 = normal)", 1.0, 5.0, 1.0, 0.2)
            uploaded = st.file_uploader("Futbol Klibi Yükle (MP4/MOV/AVI)", type=["mp4", "mov", "avi"])
            if uploaded is not None and st.button("3-Kollu Analizi Başlat", type="primary"):
                safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(uploaded.name).stem).strip("_") or "clip"
                out_dir = Path("outputs") / f"uploaded_{safe_stem}"
                out_dir.mkdir(parents=True, exist_ok=True)
                input_path = out_dir / f"input{Path(uploaded.name).suffix or '.mp4'}"
                input_path.write_bytes(uploaded.getvalue())
                try:
                    with st.spinner("3-kollu analiz (Temas + Vücut Dili + Yüz Kapısı) çalışıyor..."):
                        rep, _rep_path, ov_path = run_pipeline(
                            input_video=input_path,
                            output_dir=out_dir,
                            pose_model=pose_choice,  # type: ignore[arg-type]
                            replay_speed=replay_speed,
                            render_overlay=True,
                        )
                    st.session_state["uploaded_report_json"] = rep.model_dump_json()
                    st.session_state["uploaded_overlay_path"] = str(ov_path) if ov_path else None
                    st.session_state["uploaded_report_dir"] = str(out_dir)
                    st.success(f"Analiz tamamlandı! Kaydedildi: `{out_dir}`")
                except Exception as exc:
                    st.error(f"Pipeline hatası: {exc}. Varsayılan demo gösteriliyor.")

            cached_json = st.session_state.get("uploaded_report_json")
            if cached_json:
                selected_report = CaseReport.model_validate_json(cached_json)
                cached_ov = st.session_state.get("uploaded_overlay_path")
                cached_dir = st.session_state.get("uploaded_report_dir")
                if cached_ov and Path(cached_ov).exists():
                    overlay_video_path = Path(cached_ov)
                if cached_dir and Path(cached_dir).exists():
                    report_dir = Path(cached_dir)
            else:
                st.info("Bir klip yükleyip **3-Kollu Analizi Başlat** butonuna tıklayın.")
                selected_report = next(iter(presets.values()))

    assert selected_report is not None
    report = selected_report
    verdict = build_plain_language_verdict(report, case_key=case_key)
    weights = get_active_weights(report)

    # === HERO SECTION: Plain-Language AI Verdict vs Ground Truth ===
    banner_text = (
        f"### AI İnceleme Değerlendirmesi: {verdict['headline_tr']}\n"
        f"{verdict['one_line_summary_tr']}"
    )
    if verdict["severity_tier"] == "high":
        st.error(banner_text)
    elif verdict["severity_tier"] == "medium":
        st.warning(banner_text)
    else:
        st.success(banner_text)

    cmp_left, cmp_right = st.columns(2, gap="medium")
    with cmp_left:
        with st.container(border=True):
            st.markdown("#### Gerçekte Ne Oldu? (Hakem / Kaynak)")
            st.markdown(f"**{verdict['ground_truth']['ground_truth_verdict']}**")
            st.caption(verdict["ground_truth"]["ground_truth_detail"])
    with cmp_right:
        with st.container(border=True):
            st.markdown("#### Bizim AI Ne Tespit Etti? (Özet)")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Genel Skor", f"{report.fused_simulation_risk_score:.2f}")
            m2.metric("Temas (T1)", f"{report.track1_contact_score:.2f}")
            m3.metric("Vücut Dili (T2)", f"{report.track2_body_dive.overall_body_dive_score:.2f}")
            t3_label = f"{report.track3_facial_score:.2f}" if report.track3_facial_score is not None else "KAPALI"
            m4.metric("Yüz (T3)", t3_label)

    # === VISUAL MEDIA SECTION: Video + 3 Annotated Keyframes ===
    st.markdown("### Video & Kilit Kare İncelemesi")
    vid_col, status_col = st.columns([1.45, 0.85], gap="large")
    with vid_col:
        display_video = overlay_video_path if overlay_video_path is not None else Path(report.clip_metadata.video_path)
        if display_video.exists():
            st.video(str(display_video))
            if overlay_video_path is not None:
                st.caption(f"İşlenmiş overlay video: `{overlay_video_path}`")
        else:
            st.caption(f"Video dosyası bulunamadı (`{report.clip_metadata.video_path}`).")

    with status_col:
        st.markdown("#### Çalışma Modu & Kalite Kapıları")
        if report.operating_regime == "wide_angle_biomech_only":
            st.warning("**2-KOLLU MOD (GENİŞ AÇI)**\nTemas + Vücut Dili aktif; Yüz kolu güvenlik gereği kapalı (`%0` ağırlık).")
        else:
            st.success("**3-KOLLU MOD (YAKIN PLAN)**\nTemas + Vücut Dili + Yüz Acı Dinamikleri birlikte aktif.")

        gate_pct = report.gate_open_ratio * 100.0
        if report.gate_open_ratio >= 0.15 and report.track3_facial_score is not None:
            st.success(f"**Yüz Optik Kapısı: AÇIK (YEŞİL)** — %{gate_pct:.0f} kare geçerli")
        else:
            max_px = max((g.face_height_px for g in report.quality_gate_frames), default=0.0)
            st.error(f"**Yüz Optik Kapısı: KAPALI (KIRMIZI)** — maks. yüz `{max_px:.0f} px` (min `100 px`)")

        st.markdown("**Aktif Ağırlıklar:**")
        st.markdown(
            f"- Temas (Track 1): **`%{weights['Track 1: Contact Kinematics'] * 100:.0f}`**\n"
            f"- Vücut Dili (Track 2): **`%{weights['Track 2: Body-Language Dive Cues'] * 100:.0f}`**\n"
            f"- Yüz / Mimik (Track 3): **`%{weights['Track 3: Facial Pain Dynamics'] * 100:.0f}`**"
        )

    # 3-Column Visual Keyframe Strip
    if report_dir is not None:
        kf_specs = [
            ("1. Yaklaşma Anı", report_dir / "keyframe_approach.jpg"),
            ("2. Temas Anı", report_dir / "keyframe_contact.jpg"),
            ("3. Düşüş / Zirve İpucu Anı", report_dir / "keyframe_fall_peak.jpg"),
        ]
        existing_kfs = [(cap, p) for cap, p in kf_specs if p.exists()]
        if existing_kfs:
            st.markdown("#### Kilit Anlar (Otomatik İşaretlenmiş Kareler)")
            kf_cols = st.columns(len(existing_kfs))
            for col, (cap_text, img_path) in zip(kf_cols, existing_kfs):
                col.image(str(img_path), caption=cap_text, use_container_width=True)

    # === DETAILED TABS ===
    tab_summary, tab_charts, tab_tech = st.tabs(
        ["Temas & Vücut Dili Özeti", "Zaman Çizelgesi & Grafikler", "RefCam & Teknik Veri"]
    )

    with tab_summary:
        for title, body in verdict["track_bullets_tr"].items():
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.markdown(body)
        st.markdown("#### Tetiklenen İnceleme Bayrakları")
        for flag in report.explanation_flags:
            st.markdown(f"- {flag}")

    with tab_charts:
        st.plotly_chart(build_timeline_figure(report), use_container_width=True)
        st.plotly_chart(build_body_dive_breakdown_figure(report), use_container_width=True)

    with tab_tech:
        st.markdown("#### RefCam Optik Fizibilite Referansı")
        st.table(
            {
                "Kamera Mesafesi": ["12 m (Geniş Yayın)", "5 m (Taç Çizgisi)", "1.5 m (RefCam Yakın)", "ISO Yakın Tekrar"],
                "Tahmini Yüz Boyutu": ["~22 px", "~48 px", "~82 px (Uyarı)", ">= 120 px"],
                "Kapı Durumu": ["FAIL (Kapalı)", "POOR (Kapalı)", "MARGINAL (Kapalı)", "VIABLE (Açık)"],
            }
        )
        st.markdown("#### Klip Teknik Bilgisi")
        st.json(
            {
                "fps": report.clip_metadata.fps,
                "frames": report.clip_metadata.frame_count,
                "resolution": f"{report.clip_metadata.width}x{report.clip_metadata.height}",
                "contact_timestamp_s": report.contact_timestamp_s,
                "contact_zone": report.contact_zone,
                "pose_coverage_ratio": report.track2_body_dive.pose_coverage_ratio,
                "congruence_label": report.congruence_label,
            }
        )


if __name__ == "__main__":
    render_dashboard()
