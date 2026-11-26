# Experiments Log

1. **Exp-01 — Story Compression & Shot Pacing (360 words -> 10 shots / ~72s)**
   - **Hypothesis:** Compressing the raw ~360-word memory into 10 shots (~7s each) with ~155 Amharic words will fit the 60–90s target window without rushing narration.
   - **Change:** Authored a 10-shot `storyboard.json` with explicit `duration_sec`, `narration_am`, and `subtitle_en` per shot.
   - **Result:** Total planned duration is 72s (+3s AI end card = 75s), staying comfortably inside 60–90s.

2. **Exp-02 — Gemini TTS Endpoint & Metadata Separation**
   - **Hypothesis:** Passing style direction inside `speech_metadata` rather than prepending English style text to the Amharic prompt will prevent extra English words from being spoken aloud.
   - **Change:** Switched `pipeline/narration_stage.py` to `client.interactions.create` with `speech_metadata` for style.
   - **Result:** Resolved the `speechConfig` payload error and kept spoken output focused on Amharic narration.

3. **Exp-03 — Pacing & Fallback Model for Later Narration Shots**
   - **Hypothesis:** Adding a short inter-call pause (`pace_sec`) and a `gemini-3.8-flash-lite-tts` fallback after `gemini-3.8-flash-tts` timeouts will prevent late-shot stalls.
   - **Change:** Added per-call timeouts, status logging, pacing delay, and fallback model in `narration_stage.py`.
   - **Result:** Cached earlier shots remained untouched and remaining shots completed with clear progress visibility.

4. **Exp-04 — Stereo Format Normalization Before `sidechaincompress`**
   - **Hypothesis:** Forcing both voice and music streams into identical stereo sample format/rate (`48000 Hz`) and splitting `[voice]` with `asplit` will fix FFmpeg filtergraph binding errors.
   - **Change:** Updated `run_radio_cut` and `run_final_exports` in `pipeline/assemble_stage.py` with `aformat` and `asplit=2`.
   - **Result:** Eliminated filtergraph stream mismatch errors and produced `radio_cut.mp4` cleanly.

5. **Exp-05 — Selective Video (`use_video: true` on 6 Shots, `false` on 4 Shots)**
   - **Hypothesis:** Using animated video on 6 emotional/action shots and Ken Burns pan/zoom on 4 object/still shots will reduce GPU memory/time pressure while keeping visual variety.
   - **Change:** Set `use_video: false` on `shot_03`, `shot_05`, `shot_08`, and `shot_10` in `storyboard.json`.
   - **Result:** Reduced required GPU video shots from 10 to 6 and guaranteed complete exports even when hosted GPU notebooks hit limits.

6. **Exp-06 — Hosted GPU Platform Test: Kaggle vs. Google Colab for Video Generation**
   - **Hypothesis:** Testing video generation on Kaggle first and Google Colab second will identify whether notebook UI hangs or runtime RAM exhaustion is the primary blocker.
   - **Change:** Attempted workflow on Kaggle (kept loading/unresponsive) and moved to Google Colab up to the video generation step.
   - **Result:** Kaggle stayed stuck loading/unresponsive; Google Colab progressed up to video generation but hit RAM limits during video generation.

7. **Exp-07 — Removing Text Prompts Inside Keyframe Generation**
   - **Hypothesis:** Avoiding jersey numbers, book titles, or signs inside `image_prompt` and rendering text via SRT subtitles/FFmpeg will prevent garbled text artifacts.
   - **Change:** Kept visual prompts descriptive without embedded text and placed all English captions in `subtitle_en`.
   - **Result:** Avoided garbled AI-rendered text and kept captions crisp and editable.

8. **Exp-08 — Vertical (`9:16`) Subtitle Bottom Margin (`MarginV=95`)**
   - **Hypothesis:** Raising subtitle vertical margin on `9:16` vertical video will keep English captions clear of mobile player UI overlays.
   - **Change:** Configured `FontSize=18,MarginV=95` for `9x16` vs. `FontSize=22,MarginV=35` for `16x9` in `assemble_stage.py`.
   - **Result:** Subtitles sit cleanly inside the safe area on vertical exports.

9. **Exp-09 — Sidechain Ducking & `-14 LUFS` Loudness Target**
   - **Hypothesis:** Ducking background audio (`threshold=0.02`, `ratio=6`, `attack=300ms`, `release=1500ms`) under narration and normalizing to `-14 LUFS` (`TP=-1.0`) will keep Amharic speech intelligible over score.
   - **Change:** Applied `sidechaincompress` and `loudnorm=I=-14:TP=-1.0:LRA=11` in `assemble_stage.py`.
   - **Result:** Narration remains clear over background audio without harsh pumping.

10. **Exp-10 — Single-Shot Hash Invalidation on `storyboard.json` Edit**
    - **Hypothesis:** Editing one shot's prompt/line in `storyboard.json` will change only that shot's hash while keeping all other cached artifacts intact.
    - **Change:** Modified a single shot field in `storyboard.json` and re-ran the pipeline.
    - **Result:** Confirmed selective regeneration for the modified shot without rebuilding unchanged cached outputs.
