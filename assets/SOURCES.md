# Real Demo Clip Sources & Licenses

Fetched from Wikimedia Commons via `scripts/fetch_real_demo_clips.py` (trimmed to 5s H.264 MP4, audio stripped).

## `assets/real_wide_match.mp4`
- **Wikimedia Title:** `File:2018 FIFA U-17 Women's World Cup - New Zealand vs Canada - 22.webm`
- **License:** CC BY-SA 4.0
- **Source Page:** https://commons.wikimedia.org/wiki/File:2018_FIFA_U-17_Women%27s_World_Cup_-_New_Zealand_vs_Canada_-_22.webm
- **Role:** Wide-angle real football match clip (validates Track 1 + Track 2 with Facial Gate CLOSED).

## `assets/real_closeup_face.mp4`
- **Wikimedia Title:** `File:WIKITONGUES- John speaking English, Spanish, and Greek.webm`
- **License:** CC BY-SA 4.0
- **Source Page:** https://commons.wikimedia.org/wiki/File:WIKITONGUES-_John_speaking_English,_Spanish,_and_Greek.webm
- **Role:** Close-up real human face clip (validates Track 3 Facial Optical Quality Gate OPEN + PSPI/MAR).

# Unreal Engine Reaction Renders

`assets/unreal_reactions/` holds our own Unreal Engine 5.5 renders (30 fps, 4.8 s, H.264, no audio). The challenge happens at 0.8 s.

| Scenario | Body | Face |
| :--- | :--- | :--- |
| Real contact | `real_contact_body.mp4` | `real_contact_face.mp4` |
| No contact, simulated fall | `simulated_no_contact_body.mp4` | `simulated_no_contact_face.mp4` |
| Real contact, exaggerated afterwards | `real_contact_exaggerated_body.mp4` | `real_contact_exaggerated_face.mp4` |
| All three side by side, with labels | `comparison_body_and_face.mp4` | |

- **Character:** "Taro" from Epic Games' free MetaHumans sample (https://www.fab.com/listings/0281d63e-71f7-4e07-a344-5fa721ac4d35). Fictional; no real player or incident is shown.
- **Motion:** scripted by hand. Cue directions follow published research; timings and intensities are our assumptions.
- **Role:** illustrates what to look for. Not evidence that the pipeline detects dives.
- **Do not train models on these clips:** the sample's listing does not allow AI use, and a model would only learn our assumptions.
