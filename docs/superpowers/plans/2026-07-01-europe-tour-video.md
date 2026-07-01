# Europe Tour Video Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a polished 1080×1920 Mandarin travel sales video that replaces all presenter shots with a consistent Nezha-style animated host.

**Architecture:** HyperFrames owns the deterministic 86-second timeline, captions, transitions, and final render. Source HEVC footage is normalized to H.264, narration timing drives scene boundaries, and generated PNG/JPG assets fill the host and missing-location shots. Python tests validate the manifest and assets before browser rendering.

**Tech Stack:** HyperFrames, GSAP, FFmpeg/FFprobe, Kokoro TTS, Whisper transcription, Python 3, Pillow.

---

## File map

- `DESIGN.md`: approved red/gold visual identity and motion constraints.
- `script.txt`: exact Mandarin narration text.
- `timeline.json`: ten scenes, narration, durations, asset keys, highlight terms.
- `scripts/normalize-assets.ps1`: copy/transcode the 13 supplied source clips.
- `tests/test_timeline.py`: timeline, required-copy, duration, and asset validation.
- `assets/video/`: H.264 source footage.
- `assets/host/`: four transparent Nezha host poses.
- `assets/inserts/`: missing-location and food images.
- `assets/audio/`: narration and timed transcript.
- `index.html`: standalone HyperFrames composition.
- `output/europe-tour-final.mp4`: final deliverable.

### Task 1: Establish the project contract

**Files:**
- Create: `DESIGN.md`
- Create: `script.txt`
- Create: `timeline.json`
- Create: `tests/test_timeline.py`

- [ ] **Step 1: Write the failing manifest test**

Create a test that loads `timeline.json`, asserts exactly ten sequential scenes, total duration from 80 to 90 seconds, output size 1080×1920, and presence of `德国`, `荷兰`, `比利时`, `卢森堡`, `9月27`, `20人`, `入内参观`, and `38800元`.

- [ ] **Step 2: Run the test and verify failure**

Run: `python -m unittest tests.test_timeline -v`

Expected: FAIL because `timeline.json` does not exist.

- [ ] **Step 3: Add the approved visual identity and ten-scene manifest**

Use fixed palette `#A91518`, `#F3C75F`, `#FFF5DE`, `#15120F`; fixed output `1080×1920@30`; fixed scene durations `6,6,8,7,4,12,18,9,10,6` seconds; and the exact user-provided narration split across scenes 1–10.

- [ ] **Step 4: Re-run the test**

Expected: PASS for scene count, ordering, total duration 86 seconds, required wording, and visual settings.

- [ ] **Step 5: Initialize local source control and commit**

Run: `git init && git add DESIGN.md script.txt timeline.json tests && git commit -m "chore: define europe tour video timeline"`

### Task 2: Normalize supplied footage

**Files:**
- Create: `scripts/normalize-assets.ps1`
- Create: `assets/video/*.mp4`
- Modify: `tests/test_timeline.py`

- [ ] **Step 1: Add failing asset-path assertions**

Assert every `video` asset referenced by `timeline.json` exists and `ffprobe` reports 1080×1920 H.264 video.

- [ ] **Step 2: Verify the assertions fail**

Run: `python -m unittest tests.test_timeline.TimelineTests.test_video_assets -v`

Expected: FAIL because normalized files do not exist.

- [ ] **Step 3: Implement normalization**

The PowerShell script maps each Chinese source folder to a stable ASCII filename and runs:

```powershell
ffmpeg -y -i $source -an -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r 30 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" $destination
```

The mapping includes `van-gogh-1`, `van-gogh-2`, `steen-castle`, `neuschwanstein`, `hotel-lobby`, `tour-bus`, `beach-cafe`, `pork-knuckle`, `nuremberg`, `wurzburg`, `rothenburg`, `giethoorn`, and `airplane`.

- [ ] **Step 4: Run normalization and tests**

Expected: 13 MP4 files, all H.264, 1080×1920, 30 fps; test PASS.

- [ ] **Step 5: Commit**

Run: `git add scripts assets/video tests timeline.json && git commit -m "build: normalize europe source footage"`

### Task 3: Generate the missing visual assets

**Files:**
- Create: `assets/host/host-mic.png`
- Create: `assets/host/host-one.png`
- Create: `assets/host/host-emphasis.png`
- Create: `assets/host/host-cta.png`
- Create: `assets/inserts/kinderdijk-windmills.jpg`
- Create: `assets/inserts/berlin-new-museum.jpg`
- Create: `assets/inserts/heidelberg-autumn.jpg`
- Create: `assets/inserts/dutch-herring.jpg`
- Create: `assets/inserts/chinese-seven-dishes.jpg`
- Modify: `tests/test_timeline.py`

- [ ] **Step 1: Add failing generated-asset assertions**

Use Pillow to assert all nine files exist, host assets are RGBA with transparent corners and at least 45% non-transparent coverage, and insert images are portrait with minimum dimensions 1024×1536.

- [ ] **Step 2: Verify the assertions fail**

Expected: FAIL with the first missing asset path.

- [ ] **Step 3: Generate four consistent host poses**

Use one shared prompt: adult-proportioned 2D Chinese animation presenter inspired by Nezha visual motifs, red ribbons and red-gold clothing, stable face and costume, confident but trustworthy expression, full body, flat green chroma background, no text, no watermark. Vary only the requested pose: microphone, one finger, emphasis gesture, thumbs-up plus pointing.

- [ ] **Step 4: Remove chroma key and validate alpha**

Run the installed `remove_chroma_key.py` helper with border auto-key, soft matte, despill, and one-pixel edge contraction when needed. Save the final PNGs in `assets/host/`.

- [ ] **Step 5: Generate five portrait inserts**

Generate realistic travel photography for Kinderdijk windmills, Berlin New Museum interior, Heidelberg autumn streets, Dutch herring meal, and a Chinese seven-dish soup meal. Use natural light, no text, no logos, and no watermark.

- [ ] **Step 6: Run generated-asset tests and commit**

Expected: PASS for dimensions, modes, transparency, and file coverage.

Run: `git add assets/host assets/inserts tests && git commit -m "feat: add host and missing travel visuals"`

### Task 4: Produce narration and timing

**Files:**
- Create: `assets/audio/narration.wav`
- Create: `assets/audio/narration.srt`
- Modify: `timeline.json`

- [ ] **Step 1: Generate mature Mandarin male narration**

Run: `npx hyperframes tts script.txt --voice zm_yunjian --lang zh --output assets/audio/narration.wav`

Use normal speed; punctuation in `script.txt` supplies pauses. Verify with FFprobe that the WAV is mono or stereo PCM and between 80 and 90 seconds.

- [ ] **Step 2: Transcribe for subtitle timing**

Run: `npx hyperframes transcribe assets/audio/narration.wav --language zh`

Save/import the result as `assets/audio/narration.srt` and align scene starts to complete sentence boundaries while keeping the total duration equal to narration duration.

- [ ] **Step 3: Validate and commit**

Run the timeline tests with the actual narration duration and ensure no subtitle cue overlaps the next cue.

Run: `git add script.txt timeline.json assets/audio tests && git commit -m "feat: add timed mandarin narration"`

### Task 5: Author the HyperFrames composition

**Files:**
- Create: `index.html`

- [ ] **Step 1: Scaffold the blank composition**

Run: `npx hyperframes init . --non-interactive`

Preserve the existing project files and use a standalone `data-composition-id="europe-tour"` element at 1080×1920.

- [ ] **Step 2: Build all ten scene hero layouts**

Each scene fills the canvas, uses flexbox safe-area padding, includes the correct visual media and caption block, and keeps subtitles above the bottom 260-pixel interface exclusion zone. Presenter scenes use the four host PNGs over an office/map background; scenic scenes use normalized video or generated inserts.

- [ ] **Step 3: Add deterministic animation and transitions**

Register a paused GSAP timeline in `window.__timelines["europe-tour"]`. Give every element an entrance tween; use red-gold wipes between presenter/sales scenes, 0.3-second dissolves between scenic scenes, finite ambient host motion, and no pre-transition exit tweens. Emphasize `9月27日`, `20人`, `入内参观`, and `38800元` with scale/underline accents.

- [ ] **Step 4: Add audio and captions**

Add narration as a separate `<audio>` clip at track 20. Add source ambience as separate low-volume audio clips only where it does not compete with narration. Convert SRT cues into timed caption divs and apply warm-white text with gold keyword spans.

- [ ] **Step 5: Commit**

Run: `git add index.html DESIGN.md timeline.json && git commit -m "feat: compose europe tour sales video"`

### Task 6: Validate and render

**Files:**
- Create: `.hyperframes/` inspection artifacts
- Create: `output/europe-tour-draft.mp4`
- Create: `output/europe-tour-final.mp4`

- [ ] **Step 1: Run structural checks**

Run: `npx hyperframes lint --json`

Expected: zero errors.

- [ ] **Step 2: Run layout and contrast checks**

Run: `npx hyperframes inspect --json --samples 20`

Expected: no unintended canvas or caption overflow.

- [ ] **Step 3: Render and inspect a draft**

Run: `npx hyperframes render --quality draft --fps 30 --output output/europe-tour-draft.mp4`

Extract contact-sheet frames at the center of all ten scenes and check host consistency, scene coverage, caption safety, and keyword visibility.

- [ ] **Step 4: Render the final**

Run: `npx hyperframes render --quality high --fps 30 --strict --output output/europe-tour-final.mp4`

- [ ] **Step 5: Commit**

Run: `git add index.html timeline.json tests && git commit -m "fix: complete video quality checks"`

### Task 7: Final delivery verification

**Files:**
- Create: `output/contact-sheet.jpg`

- [ ] **Step 1: Verify media properties**

Use FFprobe to assert H.264, AAC, 1080×1920, 30 fps, duration matching narration within 0.2 seconds, and nonzero audio channels.

- [ ] **Step 2: Verify full narrative coverage**

Review the ten-scene contact sheet and confirm the four-country hook, departure date, 20-person group, interior-entry claim, hotel/meal claims, 38800-yuan price, and final red-heart CTA are visible.

- [ ] **Step 3: Report the final file**

Deliver `output/europe-tour-final.mp4` and the contact sheet; report any deliberate substitutions for unavailable source footage.
