# ContACT — 3-Track Football Foul & Dive Congruence Demo

A zero-training, pretrained 1-day prototype demonstrating a **3-Track Multimodal Contact, Body-Language Dive, and Quality-Gated Facial Pain Congruence** system for decision support on football clips.

> **Scientific & Compliance Guardrails**
> - **NOT** lie detection, emotion recognition, or an automated foul verdict.
> - Framed strictly as **Kinematic Contact + Body-Language Dive Cues + Quality-Gated Physical Pain Dynamics (Decision Support)**.
> - **IFAB Law 12:** Pain ≠ Foul.
> - **Morris & Lewis (2010):** Body-language cues are **review prompts / kinematic anomaly indicators**, NOT proof of deceptive intent.
> - **EU AI Act Recital 18:** Physical states only; no face recognition and no raw cropped face images saved to disk.

---

## Architecture

| Track | Module | Model / Method | Output |
| :--- | :--- | :--- | :--- |
| **Track 1** | `src/contact_detector.py` | Ultralytics YOLOv8n + IoU/Hungarian Tracker | Closest-pair contact score, contact timestamp, coarse impact zone (`lower_body`, `torso`, `head_face`, `none`), closing velocity, padded target ROI |
| **Track 2** | `src/body_dive.py` | MediaPipe `PoseLandmarker` (33 landmarks + 3D world coords) | Visibility-gated Morris & Lewis (2010) cues: Archer's Bow, Temporal Contiguity / Reaction Latency, Ballistic Exaggeration, Contact-to-Clutch Spatial Mismatch, Protective Reflex Deficit |
| **Track 3** | `src/quality_gate.py`, `src/face_pain.py` | MediaPipe `FaceLandmarker` (478 landmarks, ARKit blendshapes, 4x4 pose matrix) | Optical Quality Gate (`face_height >= 100 px`, `|yaw| <= 25°`, `|roll| <= 15°`, blur check), effort-adjusted PSPI (`mediapipe_proxy`, excluding dead blendshapes `cheekPuff`, `tongueOut`, `jawForward`, `jawRight`), Bartlett-style mouth-opening regularity index |
| **Fusion** | `src/fusion.py` | Adaptive Late Fusion | **Gate CLOSED** (`< 15%` open or `< 10` contiguous open frames): `45%` Contact + `55%` Body Dive + `0%` Facial. **Gate OPEN**: `35%` Contact + `40%` Body Dive + `25%` Facial Pain |
| **Pipeline & UI** | `src/pipeline.py`, `app.py` | OpenCV HUD Overlay + ffmpeg H.264 + Streamlit + Plotly | `report.json`, browser-playable `overlay.mp4`, synchronized 3-panel timeline, Morris & Lewis breakdown chart, Congruence Decision Card |

---

## Setup (Python 3.11)

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe scripts/download_models.py --all
```

*Note on `libreface`:* Tested on Windows Python 3.11; `libreface` pins incompatible older `mediapipe` versions (`0.9.3` / `0.10.5`). The default AU backend is `mediapipe_proxy` behind a pluggable `AUBackend` protocol in `src/schemas.py`.

---

## Run on Real Multi-Angle Pro Foul Clips (SoccerNet `sn-mvfoul` Samples)

Download the 5 multi-angle UCL / La Liga / EPL foul incidents into local `assets/soccernet_samples/` (gitignored so copyrighted broadcast samples are never redistributed):

```powershell
.venv\Scripts\python.exe scripts/fetch_soccernet_samples.py
.venv\Scripts\python.exe -m src.pipeline --input assets/soccernet_samples/action_0/clip_1.mp4 --out outputs/soccernet_a0_closeup --pose-model full --replay-speed 4.2
.venv\Scripts\python.exe -m src.pipeline --input assets/soccernet_samples/action_3/clip_1.mp4 --out outputs/soccernet_a3_closeup --pose-model full --replay-speed 1.8
```

- Track 3 (`src/face_pain.py`) locks **in memory** to Track 1's `target_roi` (zero cropped face images saved to disk).
- Use `--replay-speed` (e.g., `4.2` for a 4.2x slow-motion replay) to normalize reaction-latency scoring back to real time.

## Run on Real Open-License Demo Clips (Wikimedia Commons)

Fetch and trim two real CC BY-SA 4.0 clips (`assets/real_wide_match.mp4` and `assets/real_closeup_face.mp4`; sources documented in `assets/SOURCES.md`):

```powershell
.venv\Scripts\python.exe scripts/fetch_real_demo_clips.py
.venv\Scripts\python.exe -m src.pipeline --input assets/real_wide_match.mp4 --out outputs/real_wide_match --pose-model full
.venv\Scripts\python.exe -m src.pipeline --input assets/real_closeup_face.mp4 --out outputs/real_closeup_face --pose-model full
```

## Run the End-to-End Pipeline CLI (Synthetic Demo Clip)

Generate the synthetic 3-second demo clip (optional — or pass your own football MP4):

```powershell
.venv\Scripts\python.exe scripts/generate_demo_clip.py
.venv\Scripts\python.exe -m src.pipeline --input assets/demo_case.mp4 --out outputs/demo_case --pose-model lite
```

This writes:
- `outputs/demo_case/report.json` (validated `CaseReport`)
- `outputs/demo_case/overlay.mp4` (annotated video with Track 1 boxes, Track 2 color-coded skeleton, Track 3 gate-only face mesh, and top-left HUD)

---

## Launch the Streamlit Demo Dashboard

```powershell
.venv\Scripts\streamlit.exe run app.py
```

The dashboard supports:
1. **Load Precomputed Demo** (two built-in presets: *Wide-Angle Dive* vs *Close-Up ISO Genuine Pain*)
2. **Load Generated Output (`outputs/`)** (loads `report.json` paired with `overlay.mp4`)
3. **Upload Clip** (runs `src/pipeline.py` directly with live progress spinner)

---

## Run Tests

```powershell
.venv\Scripts\pytest.exe -q
```
