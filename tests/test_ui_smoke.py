"""Smoke tests for src/mock_data.py and app.py (no Streamlit runtime required)."""

from __future__ import annotations

import plotly.graph_objects as go
import pytest

import app
from src.mock_data import build_plain_language_verdict, get_demo_presets, load_case_report
from src.schemas import CaseReport


def test_demo_presets_valid_and_json_roundtrip(tmp_path) -> None:
    presets = get_demo_presets()
    assert len(presets) == 2

    wide = presets["Wide-Angle Dive (Facial Gate Closed)"]
    closeup = presets["Close-Up ISO Genuine Pain (Full 3-Track)"]

    assert wide.operating_regime == "wide_angle_biomech_only"
    assert wide.track3_facial_score is None
    assert wide.gate_open_ratio == pytest.approx(0.0)

    assert closeup.operating_regime == "closeup_multimodal_3track"
    assert closeup.track3_facial_score is not None
    assert closeup.gate_open_ratio >= 0.70

    for idx, report in enumerate([wide, closeup]):
        out = report.to_json_file(tmp_path / f"preset_{idx}.json")
        reloaded = load_case_report(out)
        assert isinstance(reloaded, CaseReport)
        assert reloaded == report


def test_app_figures_and_weights() -> None:
    presets = get_demo_presets()
    wide = presets["Wide-Angle Dive (Facial Gate Closed)"]
    closeup = presets["Close-Up ISO Genuine Pain (Full 3-Track)"]

    w_wide = app.get_active_weights(wide)
    assert w_wide["Track 3: Facial Pain Dynamics"] == pytest.approx(0.0)
    assert sum(w_wide.values()) == pytest.approx(1.0)

    w_close = app.get_active_weights(closeup)
    expected_t3 = 0.25 / (0.35 + 0.40 * closeup.track2_body_dive.pose_coverage_ratio + 0.25)
    assert w_close["Track 3: Facial Pain Dynamics"] == pytest.approx(expected_t3, abs=1e-5)
    assert sum(w_close.values()) == pytest.approx(1.0)

    for report in (wide, closeup):
        tl_fig = app.build_timeline_figure(report)
        bd_fig = app.build_body_dive_breakdown_figure(report)
        assert isinstance(tl_fig, go.Figure)
        assert isinstance(bd_fig, go.Figure)
        assert len(bd_fig.data) == 1


def test_plain_language_verdict_builder() -> None:
    presets = get_demo_presets()
    wide = presets["Wide-Angle Dive (Facial Gate Closed)"]
    closeup = presets["Close-Up ISO Genuine Pain (Full 3-Track)"]

    v_wide = build_plain_language_verdict(wide, case_key="bellingham_replay")
    assert v_wide["severity_tier"] == "high"
    assert "Bellingham" in v_wide["ground_truth"]["title"]
    assert "Kol 1 — Temas" in v_wide["track_bullets_tr"]

    v_close = build_plain_language_verdict(closeup)
    assert v_close["severity_tier"] == "low"
    assert "AÇIK" in v_close["track_bullets_tr"]["Kol 3 — Yüz / Mimik Kapısı"]
