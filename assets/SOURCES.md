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

# Face Reading Examples

`assets/face_reading_examples/` holds openly licensed or public domain clips and photos of facial movement under different conditions.

| File | Shows | Credit and source | License | Changes |
| :--- | :--- | :--- | :--- | :--- |
| `real_pain_pepper_spray.webm` | Real pain: Marine after pepper spray in military police training | [U.S. Marine Corps / DVIDS](https://www.dvidshub.net/video/810391/mcas-yuma-oc-spray) | Public domain | trimmed, re-encoded |
| `real_pain_rinsing_eyes.webm` | Real pain: another trainee rinsing their eyes, face mostly covered | [U.S. Marine Corps / DVIDS](https://www.dvidshub.net/video/810391/mcas-yuma-oc-spray) | Public domain | trimmed, re-encoded |
| `clinton_1998_denial.webm` | Denial; on 17 Aug 1998 he said "I misled people" | [Miller Center of Public Affairs](https://commons.wikimedia.org/wiki/File:Response_to_the_Lewinsky_Allegations_%28January_26,_1998%29_Bill_Clinton.ogv) | Public domain | trimmed, re-encoded |
| `clinton_1998_ordinary_speech.webm` | Ordinary stretch of the same speech, used as his baseline | [Miller Center of Public Affairs](https://commons.wikimedia.org/wiki/File:Response_to_the_Lewinsky_Allegations_%28January_26,_1998%29_Bill_Clinton.ogv) | Public domain | trimmed, re-encoded |
| `reagan_1986_address_excerpt.webm` | Closing part of the Iran arms address; on 4 Mar 1987 he said the evidence contradicted his claim | [Reagan Library](https://commons.wikimedia.org/wiki/File:President_Reagan%27s_Address_to_the_Nation_on_the_Iran-Contra_Controversy,_November_13,_1986.webm) | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | trimmed, re-encoded |
| `crying_toulon_1940.webm` | Man weeping as French troops leave, 1940 | [Frank Capra](https://commons.wikimedia.org/wiki/File:Frenchmanweeps1940.ogv) | Public domain | Commons WebM transcode |
| `posed_surprise.webm` | Posed surprise | [Clément Bucco-Lechat](https://commons.wikimedia.org/wiki/File:20140529_-_Surprised.webm) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | none |
| `posed_frown.webm` | Posed frown | [Clément Bucco-Lechat](https://commons.wikimedia.org/wiki/File:20140529_-_Frowning.webm) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | none |
| `posed_smile.webm` | Posed smile | [Clément Bucco-Lechat](https://commons.wikimedia.org/wiki/File:20140529_-_Smiling.webm) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | none |
| `posed_blinking.webm` | Deliberate blinking | [Clément Bucco-Lechat](https://commons.wikimedia.org/wiki/File:20140529_-_Blinking.webm) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | none |
| `posed_bad_surprise.webm` | Posed "bad surprise" | [Clément Bucco-Lechat](https://commons.wikimedia.org/wiki/File:20140529_-_Badly_surprised.webm) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | none |
| `eye_tracking_infrared.webm` | Infrared eye-tracking recording | [InkassoSchroeder](https://commons.wikimedia.org/wiki/File:This_shows_a_recording_of_the_eye_movements_of_a_participant_looking_freely_at_a_picture.webm) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | none |
| `duchenne_pain_1.jpg` | Expression catalogued as pain, induced by electrical current | [Wellcome Collection](https://commons.wikimedia.org/wiki/File:Experiments_in_physiology._Facial_expressions;_pain_Wellcome_L0040062.jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | resized |
| `duchenne_pain_2.jpg` | Expression catalogued as pain, induced by electrical current | [Wellcome Collection](https://commons.wikimedia.org/wiki/File:Experiments_in_physiology._Facial_expressions;_Extreme_pain_Wellcome_L0040064.jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | resized |
| `duchenne_pain_3.jpg` | Expression catalogued as pain, induced by electrical current | [Wellcome Collection](https://commons.wikimedia.org/wiki/File:Experiments_in_physiology._Facial_expressions;_Pain_Wellcome_L0040067.jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | resized |
| `duchenne_pain_4.jpg` | Expression catalogued as pain, induced by electrical current | [Wellcome Collection](https://commons.wikimedia.org/wiki/File:Experiments_in_physiology._Facial_expressions;_Pain_Wellcome_L0040094.jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | resized |
| `duchenne_pain_5.jpg` | Expression catalogued as pain, induced by electrical current | [Wellcome Collection](https://commons.wikimedia.org/wiki/File:Experiments_in_physiology._Facial_expressions;_Pain_Wellcome_L0040116.jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | resized |
| `duchenne_fright.jpg` | Expression catalogued as fright, induced by electrical current | [Wellcome Collection](https://commons.wikimedia.org/wiki/File:Experiments_in_physiology._Facial_expressions;_Fright_Wellcome_L0040109.jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | resized |
| `polygraph_fbi_1970s.jpg` | Polygraph demonstration | [Federal Bureau of Investigation](https://commons.wikimedia.org/wiki/File:Administration_of_Polygraph.jpg) | Public domain | resized |
| `polygraph_1945.jpg` | Polygraph security screening | [Ed Westcott](https://commons.wikimedia.org/wiki/File:Lie_detector_test.jpg) | Public domain | resized |

- **Not for lie detection or emotion recognition.** The two political speeches show that a face alone does not reveal a false statement. They are not labelled training data.
- **Real or posed:** the pepper spray, Clinton, Reagan and 1940 clips show real events. The `posed_*` clips were performed for the camera. In the Duchenne photos, electrical current moved the muscles.
- **Reagan excerpt:** located from the published transcript. The exact second of the denial has not been checked by ear.
- **Known pitfall for Track 3:** MediaPipe scores the real pain grimace in `real_pain_pepper_spray.webm` as a smile (left/right mean of `mouthSmile` up to 0.98, against 0.26 in `posed_smile.webm`).
- **People shown:** the licenses cover copyright only. Publicity and privacy rights of the people shown still apply.
- **Required notice for the pepper spray clips:** "The appearance of U.S. Department of War (DoW) visual information does not imply or constitute DoW endorsement."
