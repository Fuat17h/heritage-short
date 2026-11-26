# Costs, Latency & Quota Notes

## Summary Table

| Stage               | Tool / Model Used                                                          | Direct Cost (User)         | List-Price Equivalent (Est.)       | Observed Behavior & Notes                                                                               |
| :------------------ | :------------------------------------------------------------------------- | :------------------------- | :--------------------------------- | :------------------------------------------------------------------------------------------------------ |
| Script & Storyboard | Storyboard JSON + Gemini models                                            | `$0.00` (Free tier)        | `~$0.01–$0.05`                     | Structured into 10 shots (~72s) with Amharic narration & English subtitles.                             |
| Narration           | Gemini TTS (`gemini-3.8-flash-tts` / fallback `gemini-3.8-flash-lite-tts`) | `$0.00` (Free tier)        | `~$0.05–$0.20`                     | 10 Amharic WAV clips; first 6 fast, later shots slower (mitigated via caching, pacing & fallback).      |
| Keyframes           | Cloudflare Workers AI (FLUX family)                                        | `$0.00` (Free allowance)   | `~$0.05–$0.30`                     | Reference sheet + per-shot keyframes cached by SHA-256 input hash.                                      |
| Moving Shots        | Kaggle / Colab (attempted) + FFmpeg `zoompan`                              | `$0.00`                    | `~$0.20–$1.50` (hosted GPU equiv.) | Kaggle hung loading; Colab hit RAM limit at video generation; FFmpeg fallback completed shots reliably. |
| Music / Score       | Placeholder / ACE-Step 1.5 path                                            | `$0.00` (MIT open weights) | `~$0.05–$0.25`                     | Ducked under narration (`sidechaincompress`) in assembly.                                               |
| Assembly & Export   | Local FFmpeg (`16:9` & `9:16` + SRT burn-in + end card)                    | `$0.00` (Local)            | `$0.00` (Local compute)            | Deterministic local export with `-14 LUFS` normalization and AI end card.                               |

## Key Constraints Observed

- **Compute / Memory Bottleneck:** Hosted GPU notebooks were the main friction point—Kaggle kept loading/unresponsive and Google Colab required more RAM at the video generation step.
- **Quota & Caching Strategy:** Hashing every input and skipping unchanged artifacts prevents re-spending API calls or compute time on unaffected shots. See `runs.jsonl` for exact per-call timestamps and latencies.
