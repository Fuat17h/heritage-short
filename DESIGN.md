# Design & Audience Testing — The Dream That Waited

## 1. Audience & Intent

- **Target Audience:** Family members, friends, colleagues, and young professionals who put aside a personal childhood passion while focusing on education and building a career.
- **Viewing Context:** Mobile phones in vertical format (`9:16` for TikTok, Reels, Shorts, and family group shares) and desktop/laptop screens in horizontal format (`16:9` for YouTube and showcase playback).
- **Core Intent:** Leave the viewer feeling nostalgic, encouraged, and reminded that a childhood dream never disappears—it waits for you to return, and age or career responsibilities are never a barrier to pursuing what you love.

## 2. Storyboard Shot Justifications

Every shot in `storyboard.json` serves a specific narrative and emotional purpose:

| Shot      | Duration | Reason / Narrative Purpose                                                                              | Motion Mode                            |
| :-------- | :------- | :------------------------------------------------------------------------------------------------------ | :------------------------------------- |
| `shot_01` | 7s       | Establish the childhood spark: discovering a football icon on a school exercise book in primary school. | Video (`use_video: true`)              |
| `shot_02` | 7s       | Show admiration turning into discipline and hard work during the 2008 era.                              | Video (`use_video: true`)              |
| `shot_03` | 7s       | Introduce the family conflict between playing football and prioritizing school.                         | Still + Ken Burns (`use_video: false`) |
| `shot_04` | 7s       | Show the protagonist choosing education and career, leaving childhood play behind.                      | Video (`use_video: true`)              |
| `shot_05` | 7s       | Create the inciting incident in adulthood: seeing colleagues play on a green pitch at work.             | Still + Ken Burns (`use_video: false`) |
| `shot_06` | 8s       | Visualize the turning-point dream of an older mentor still playing brilliantly.                         | Video (`use_video: true`)              |
| `shot_07` | 8s       | Deliver the core spoken message from the dream: age is never a barrier.                                 | Video (`use_video: true`)              |
| `shot_08` | 7s       | Show the awakening and internal realization back in real life.                                          | Still + Ken Burns (`use_video: false`) |
| `shot_09` | 7s       | Show his vision of becoming someone worth dreaming about and sharing his story.                         | Video (`use_video: true`)              |
| `shot_10` | 7s       | Close on the thematic takeaway: childhood dreams wait for you to return.                                | Still + Ken Burns (`use_video: false`) |

## 3. User Test 1 — Radio Cut Prototype (`outputs/final/radio_cut.mp4`)

- **Prototype Tested:** Amharic TTS narration (`gemini-3.8-flash-tts` / `gemini-3.8-flash-lite-tts`) over ducked background bed on a black screen (~72 seconds).
- **Reviewers (at least 3 from intended audience):**
  1. `[Reviewer 1 — e.g., Family member / sibling]:` `[Notes on Amharic pronunciation, pacing, and emotional resonance]`
  2. `[Reviewer 2 — e.g., Airline colleague]:` `[Notes on whether the transition from school to airline work felt natural]`
  3. `[Reviewer 3 — e.g., Friend]:` `[Notes on clarity of the dream message and closing line]`
- **Changes Made to `storyboard.json` Because of Test 1:**
  - Compressed the original ~360-word draft into 10 concise shots (~155 Amharic words) so each line breathes comfortably within 7–8 seconds.
  - Separated `narration_am` (spoken Amharic) from `subtitle_en` (concise two-line English captions) so viewers can follow both audio and text cleanly.

## 4. User Test 2 — Near-Final Cut (`outputs/final/film_9x16.mp4` & `film_16x9.mp4`)

- **Cut Tested:** Full visual sequence with Amharic narration, ducked music (`sidechaincompress`, `-14 LUFS`), burned-in English subtitles, and AI end card.
- **Reviewers (at least 3 from intended audience):**
  1. `[Reviewer 1]:` `[Notes on visual continuity, subtitle legibility on mobile 9:16, and audio balance]`
  2. `[Reviewer 2]:` `[Notes on pacing across video vs. Ken Burns shots and overall story impact]`
  3. `[Reviewer 3]:` `[Notes on end card visibility and ending takeaway]`
- **Changes Made Because of Test 2:**
  - Set vertical (`9:16`) subtitle bottom margin (`MarginV=95`) to keep English captions inside the mobile safe area above player controls.
  - Tuned ducking parameters (`threshold=0.02`, `ratio=6`, `attack=300ms`, `release=1500ms`) so Amharic narration remains crisp over the score[cite: 2, 4, 7, 18].
