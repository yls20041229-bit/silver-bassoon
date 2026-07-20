# Italy Sicily Shot Selector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create and run a local candidate selector for the Italy/Sicily vertical short-video script.

**Architecture:** Add a focused Python module for shot parsing, asset scoring, candidate ranking, and FFmpeg exports. Connect it to the existing command-line entry point with a `select-shots` subcommand.

**Tech Stack:** Python 3.12, FFmpeg/FFprobe, Pillow, optional OpenCV/NumPy/CLIP when locally available.

## Global Constraints

- Do not delete original source media.
- Source scanning only considers MP4/MOV-compatible video files.
- Export candidates as 1080x1920, 30fps, silent MP4.
- Generate three 3-second candidates for every parsed shot.
- Generate `preview_contact_sheet.jpg` and CSV candidate tables.
- Use no network downloads.

---

### Task 1: Tests

**Files:**
- Create: `tests/test_shot_selector.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Consumes: planned `travel_poster_video.shot_selector` functions.
- Produces: failing tests for parser, discovery, scoring, ranking, and CLI wiring.

- [ ] Write tests for `parse_shot_specs`, `discover_source_videos`, `score_image`, `select_candidates_for_shot`, and CLI parsing.
- [ ] Run the tests and confirm they fail because the module and command do not exist.

### Task 2: Core Module

**Files:**
- Create: `src/travel_poster_video/shot_selector.py`

**Interfaces:**
- Produces: `ShotSpec`, `VideoMetadata`, `FrameAnalysis`, `Candidate`, `parse_shot_specs`, `discover_source_videos`, `score_image`, `select_candidates_for_shot`, `run_shot_selection`.

- [ ] Implement dataclasses and parser.
- [ ] Implement source discovery and FFprobe metadata.
- [ ] Implement thumbnail extraction with FFmpeg.
- [ ] Implement image quality scoring.
- [ ] Implement keyword and alias matching.
- [ ] Implement candidate ranking and output table generation.

### Task 3: Exports

**Files:**
- Modify: `src/travel_poster_video/shot_selector.py`

**Interfaces:**
- Consumes: selected `Candidate` objects.
- Produces: MP4 candidates, preview frames, contact sheet, CSV, metadata JSON, report text.

- [ ] Add FFmpeg vertical render filters.
- [ ] Add first-frame extraction and contact sheet generation.
- [ ] Add CSV/report writers.

### Task 4: CLI

**Files:**
- Modify: `src/travel_poster_video/cli.py`

**Interfaces:**
- Consumes: `run_shot_selection`.
- Produces: `travel-poster-video select-shots`.

- [ ] Add parser arguments for script, output directory, repeated video directories, repeated source files, clip length, candidate count, and preset.
- [ ] Print produced artifact paths.

### Task 5: Verification and Real Run

**Files:**
- No source changes unless verification finds defects.

**Interfaces:**
- Consumes: user-provided video list and script.
- Produces: completed output directory.

- [ ] Run focused tests.
- [ ] Run the selector against the actual local files.
- [ ] Probe outputs and confirm clips are silent 1080x1920 MP4 files.
- [ ] Confirm CSV, contact sheet, thumbnails, and report exist.
