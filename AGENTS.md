# Project Rules: 3-Track Football Foul & Dive Congruence 1-Day Demo

## Scope & Scientific Guardrails

- This is a 1-day, zero-training, pretrained prototype demonstrating a 3-Track Multimodal Contact, Body-Language Dive, and Quality-Gated Facial Pain Congruence system on a single football clip.
- **NEVER** frame outputs as "lie detection", "emotion recognition", or an automated "foul verdict". Frame strictly as **"Kinematic Contact + Body-Language Dive Cues + Quality-Gated Physical Pain Dynamics (Decision Support)"**.
- Explicitly treat Morris & Lewis (2010) body-language cues as **review prompts / kinematic anomaly indicators**, NOT proof of deceptive intent.
- Do **NOT** implement face recognition or save raw cropped face images to disk.

## 3-Track Architecture

- **Track 1 (`src/contact_detector.py`)**: YOLOv8n player detection & tracking -> closest-pair contact score, estimated contact timestamp, coarse impact zone (`lower_body`, `torso`, `head_face`, `none`), defender closing velocity, and padded target-player ROI bounding boxes.
- **Track 2 (`src/body_dive.py`)**: MediaPipe PoseLandmarker (33 landmarks + hip-centered 3D `world_landmarks` in meters) run on the padded target-player ROI from Track 1 -> computes explicit Morris & Lewis (2010) body-language dive indicators:
  - **Archer's Bow score**: head tilted back, torso/chest arched, both arms raised upward/backward rather than reaching down in a protective fall reflex, bilateral knee flexion lifting feet backward.
  - **Temporal Contiguity / Reaction Latency**: delay between contact frame and fall initiation, or pre-emptive collapse before contact.
  - **Ballistic Continuity / Exaggeration score**: excessive airborne leap or displacement/recoil mismatched with defender closing speed.
  - **Contact-to-Clutch Spatial Mismatch**: wrists (`15`/`16`) clutching a body zone such as head/face (`0`/`7`/`8`) that contradicts Track 1's estimated impact zone.
- **Track 3 (`src/quality_gate.py`, `src/face_pain.py`)**: MediaPipe FaceLandmarker (`runningMode=VIDEO`, 478 landmarks, 52 ARKit blendshapes, 4x4 transformation matrix) + optional LibreFace AU backend (graceful fallback to clearly labeled `mediapipe_proxy`, strictly excluding dead blendshapes: `cheekPuff`, `tongueOut`, `jawForward`, `jawRight`).

## Mandatory Quality & Confidence Gates

- **Track 2 Pose Gate**: weight every frame's dive cues by mean landmark visibility of relevant joints; mark frames with visibility `< 0.5` as low-confidence.
- **Track 3 Facial Optical Gate**:
  - face height `>= 100 px` (warn `60-100 px`; **GATE CLOSED** `< 100 px`),
  - head pose `|yaw| <= 25 deg` and `|roll| <= 15 deg` from 4x4 transformation matrix,
  - Laplacian blur variance above threshold.
- **Adaptive Late Fusion**:
  - If Facial Gate is **CLOSED** (e.g., wide broadcast angle), facial weight **MUST** be `0.0` and weights shift 100% to Track 1 + Track 2 (`45%` Contact + `55%` Body-Language Dive).
  - If Facial Gate is **OPEN** (e.g., close-up ISO replay with `>= 10` contiguous open frames), fuse all 3 tracks (`35%` Contact + `40%` Body-Language Dive + `25%` Facial Pain Dynamics).

## Tech Stack & Verification

- Python 3.11 (`.venv`), OpenCV, NumPy, SciPy, Pandas, Ultralytics YOLOv8n, MediaPipe Tasks API (`PoseLandmarker` + `FaceLandmarker`), Plotly, Streamlit, Pytest, Pydantic v2.
- Every module must have deterministic unit/smoke tests in `tests/` runnable via `pytest -q`.
- Never mark a phase complete until `pytest -q` passes with zero errors.
