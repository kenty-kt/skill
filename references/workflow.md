# Japanese Podcast Workflow Reference

## Complete Step-by-Step Guide

### Step 0: Setup

Working directory: `/root/.openclaw/workspace/japanese-podcast/`

Required:
- `ANTHROPIC_API_KEY` in `.env`
- `edge-tts`: `pip install edge-tts`
- `ffmpeg` installed
- Background image: `output/ep01_real/studio_bg.jpg`
- Font: `/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc`

### Step 1: Get Transcript

Option A — User pastes YouTube transcript → save directly:
```bash
cat > downloads/VIDEO_ID_transcript.txt << 'EOF'
[paste transcript here]
EOF
```

Option B — yt-dlp (if not IP-blocked):
```bash
yt-dlp --write-auto-sub --sub-lang ja --skip-download \
  "https://www.youtube.com/watch?v=VIDEO_ID" \
  -o "downloads/%(id)s"
```

### Step 2: Generate Script

```python
# If lines < 100 after first generation, use extend_script():
from scripts.generate_script import generate_script, extend_script

data = generate_script(transcript, "ep07", target_lines=115)
lines = len([l for l in data['script'].split('\n') if l.strip()])

if lines < 100:
    data = extend_script(data, "ep07", additional_content="""
    追加内容の説明（まとめ・重要単語おさらい・締めなど）
    """, target_add=30)
```

### Step 3: Generate Audio

Audio generation takes ~3-5 min for 100 lines. Line files saved to `/tmp/epXX_lines/`.

**Important**: Keep `/tmp/epXX_lines/` intact — needed for subtitle timing in Step 4.

### Step 4: Generate Subtitles

Subtitle positioning (1920px height):
- Waveform: y=1535 to y=1675 (140px tall)
- Subtitles appear **below** waveform
- `margin-ja=500` → JA text bottom at y=1420 from top (too high)
- `margin-ja=183` → JA text at waveform bottom + 20px ✓
- **User-confirmed setting: `margin-ja=500, margin-zh=550`**

ASS style params (Alignment=2 = bottom-center):
- MarginV = distance from bottom of video to bottom of text

### Step 5: Render Video

Title text escaping for ffmpeg drawtext:
- Apostrophes: escape as `\'` or avoid
- Single quotes: wrap text in double quotes in shell
- Japanese text with `'` quotes: use `\:` escaping

Example for title with special chars:
```bash
--title "渋沢栄一の教え"  # OK
--title "Don\\'t Stop"    # escape apostrophes
```

### Step 6: Send to Telegram

Audio (≤50MB): send directly via message tool or curl.

Video:
- 1080p original: stays on server (>50MB)  
- Compress to 540p for Telegram preview:
  ```bash
  ffmpeg -i podcast.mp4 -c:v libx264 -preset ultrafast -crf 35 \
    -vf scale=540:960 -c:a aac -b:a 96k podcast_tg.mp4 -y
  ```
- Bot token: `/root/.openclaw/openclaw.json` → `channels.telegram.botToken`
- Chat ID: `-5220192805`

## Troubleshooting

### Audio has non-monotonous DTS
Always use the `_fixed.mp3` (re-encoded) version for video rendering, not raw concatenated.

### ffmpeg subtitles filter fails
Check ASS file path has no spaces. Use absolute path:
```bash
subtitles='/absolute/path/to/subtitle.ass'
```

### Script lines not parsed
Line format must be exactly: `A：「text」` or `B：「text」`
Check for Unicode curly quotes vs straight quotes.

### edge-tts rate limit
Add 0.1s sleep between requests if getting errors:
```python
await asyncio.sleep(0.1)
```

### Video too large for Telegram
Telegram Bot API limit: 50MB. Compress with crf=35, scale=540:960 → ~24MB for 12-min video.

## Episode History

| EP | Topic | Duration | Lines | Source YT ID |
|----|-------|----------|-------|--------------|
| 01 | AI & 仕事の未来 | 9:43 | ~80 | - |
| 02 | DeepSeekショック | 15:09 | 113 | gAwuyVyDhxE |
| 03 | 自己肯定感を高める方法 | 13:40 | 149 | FkYDxRr5558 |
| 04 | 40代から最高の生き方 | 13:44 | 104 | 0R-yzyAY--M |
| 05 | 渋沢栄一『論語と算盤』 | 12:10 | 100 | Fc5gzZoIF-A |
| 06 | 一流の雑談力 | 10:46 | 105 | p2Qkl30HiL4 |
