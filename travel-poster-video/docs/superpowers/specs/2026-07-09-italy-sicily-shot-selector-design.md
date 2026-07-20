# Italy Sicily Shot Selector Design

## Goal

Build a local tool that scans the provided Italy/Sicily video assets, samples frames every second, scores frame quality, picks three 3-second candidates for each script shot, exports vertical muted MP4 clips, and creates a contact sheet plus CSV for review.

## Inputs

- Script text: `C:\Users\49167\.codex\attachments\af6c252f-6224-4455-a116-385d9927eceb\pasted-text.txt`
- Source videos: explicit MP4 files in `D:\google浏览器下载`
- Output directory: `D:\意大利西西里16日素材\99_自动选段结果`

## Architecture

Add a focused `travel_poster_video.shot_selector` module. It owns script parsing, media probing, thumbnail extraction, image scoring, candidate ranking, clip rendering, CSV writing, and contact sheet generation. The existing CLI gains a `select-shots` command that calls the module.

Matching uses filename/path keyword scoring first, then image quality. CLIP/OpenCLIP is optional: if a local package and model can be loaded, frame-text similarity can be added to the score; otherwise the tool records that local CLIP is unavailable and continues without network downloads.

## Outputs

- `thumbnails/`: sampled frames, one frame per second for each video.
- `candidates/`: three muted 1080x1920 MP4 candidates per shot.
- `preview_frames/`: first frame from each candidate clip.
- `preview_contact_sheet.jpg`: review grid.
- `shot_candidates.csv`: primary candidate table.
- `shot_list.csv`: duplicate table for compatibility with the script wording.
- `missing_assets_report.txt`: shots with weak or substitute matches.
- `source_metadata.json`: probed source metadata.

## Selection Rules

1. Keep original source files untouched.
2. Ignore non-video files for source scanning.
3. Prefer exact filename/path keyword matches for each shot.
4. Use project-specific aliases for known assets such as `口播`, `西西里航拍`, `古希腊`, and `路线图`.
5. Score frames for sharpness, brightness, vertical-crop suitability, black borders, and blur.
6. Pick three candidates per shot while avoiding near-duplicate starts from the same source when possible.
7. Render every candidate as a silent 1080x1920 MP4 at 30fps.
8. Use blur-background vertical conversion for wide landscape clips to avoid cutting off landmarks.

## Error Handling

- Missing video directories are ignored if explicit source files are provided.
- Missing explicit files are reported before processing.
- Videos shorter than the requested 3-second clip length are skipped.
- If no strong keyword match exists, the CSV reason marks the clip as substitute material.

## Testing

Unit tests cover script parsing, source discovery, frame quality scoring, candidate ranking, and CLI argument parsing. FFmpeg-heavy behavior is verified by running the tool on the real local assets.
