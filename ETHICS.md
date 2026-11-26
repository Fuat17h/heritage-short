# Ethics, Consent, Licences & AI Labelling

## 1. Consent for Likeness and Voice

- **No Real Person's Voice Cloned:** Narration is synthesized with Gemini TTS (`narration_am` in Amharic) rather than cloning a real person's voice.
- **Depictions & Real Individuals:** This story draws on a personal memory and football role-model inspiration (Cristiano Ronaldo) portrayed through fictionalized/stylized characters rather than real-person likeness capture or voice cloning. If any real family member, colleague, or friend is depicted or has their voice/likeness used in future iterations, their explicit informed consent will be recorded here **before** generating any media of them.
- **Audience Testers:** Feedback from audience reviewers (radio cut and near-final cut) is summarized anonymously in `DESIGN.md` with their permission.

## 2. Model & Output Licences

- **Code & Pipeline:** Custom Python orchestration scripts and FFmpeg assembly steps in this repository.
- **Gemini API / TTS:** Subject to Google API / Gemini terms of service; check current data-use terms for free-tier endpoints and avoid sending sensitive private family data to free external endpoints.
- **Cloudflare Workers AI (FLUX):** Subject to Cloudflare Workers AI terms and model licence terms (e.g., Apache 2.0 where applicable for open/distilled variants; verify specific model licence before commercial release).
- **Wan 2.2 / ACE-Step 1.5:** Wan 2.2 is released under Apache 2.0 and ACE-Step 1.5 under MIT (per the challenge documentation); verify exact checkpoint/weights terms if importing external outputs.
- **FFmpeg:** Open-source multimedia framework (LGPL/GPL depending on build configuration).

## 3. AI Labelling & Provenance

- **Visible AI End Card:** Every exported video (`film_16x9.mp4` and `film_9x16.mp4`) includes a visible end card stating the film was made with AI.
- **Platform Disclosure:** When publishing the film publicly (e.g., YouTube, TikTok, Instagram/Meta, or showcase platform), the platform's realistic/synthetic AI content disclosure toggle will be switched **ON**, and the post will be written in the author's own voice.
- **Metadata Integrity:** Avoid stripping provenance metadata or watermarks from generated media.
