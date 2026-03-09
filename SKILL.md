---
name: japanese-podcast
description: >
  Generate Japanese N3-level podcast videos from YouTube transcripts.
  Full pipeline: transcript to dialogue script (A/B format, two hosts) to TTS audio
  (edge-tts, male+female voices) to 9:16 vertical video (1080x1920) with waveform,
  white/yellow title, and bilingual Japanese+Chinese subtitles.
  Use when: (1) user provides a YouTube video ID or pastes a transcript and wants a
  Japanese podcast episode, (2) generating N3-level Japanese learning content,
  (3) creating short-form vertical podcast videos for Xiaohongshu/Douyin/Reels.
  Scripts start immediately with topic, no self-introduction.
  Output goes to output/epXX/ directory.
---

# Japanese Podcast Pipeline

Full pipeline for generating Japanese N3-level podcast videos from source transcripts.

## Workflow Overview

1. **Save transcript** → `downloads/{videoID}_transcript.txt`
2. **Generate script** → `output/epXX/script_final.json` (100–125 lines ≈ 12–15 min)
3. **Generate audio** → `output/epXX/epXX_fixed.mp3`
4. **Generate subtitles** → `output/epXX/subtitle.ass` (JP + ZH)
5. **Render video** → `output/epXX/podcast.mp4` (1080×1920)
6. **Compress for Telegram** → `output/epXX/podcast_tg.mp4` (~24MB, 540p)

Run from `/root/.openclaw/workspace/japanese-podcast/`.

## Scripts

### 1. generate_script.py
Generates A/B dialogue script from transcript using Claude claude-haiku-4-5.

```bash
python3 scripts/generate_script.py \
  --transcript downloads/VIDEO_ID_transcript.txt \
  --episode ep07 \
  --lines 115
```

If output is <100 lines, call `extend_script()` from the script or re-run with more content.
Target: **100–125 lines** (≈12–15 min at ~8 sec/line average).

### 2. generate_audio.py
Generates TTS audio using edge-tts (free Microsoft Azure TTS).

```bash
python3 scripts/generate_audio.py \
  --script output/ep07/script_final.json \
  --episode ep07
```

- Voice A (male): `ja-JP-KeitaNeural`
- Voice B (female): `ja-JP-NanamiNeural`
- Silence between lines: 0.4s
- Output: `output/ep07/ep07_fixed.mp3`

### 3. generate_subtitles.py
Generates bilingual ASS subtitle file. Requires audio files in `/tmp/epXX_lines/` (created by generate_audio.py).

```bash
python3 scripts/generate_subtitles.py \
  --script output/ep07/script_final.json \
  --episode ep07 \
  --margin-ja 500 \
  --margin-zh 550
```

- `--margin-ja`: Bottom margin for Japanese subtitle (default 500px)
- `--margin-zh`: Bottom margin for Chinese subtitle (default 550px = below JA)
- Japanese text: white, fontsize 42
- Chinese text: yellow (#FFEE88), fontsize 34

### 4. render_video.py
Renders final video with background, waveform, title text, and subtitles.

```bash
python3 scripts/render_video.py \
  --audio output/ep07/ep07_fixed.mp3 \
  --episode ep07 \
  --title "タイトルテキスト" \
  --ass output/ep07/subtitle.ass \
  --title-y 390 \
  --compress
```

- Background: `output/ep01_real/studio_bg.jpg` (default)
- Title: white text, yellow glow border (`bordercolor=0xffcc00`, `borderw=10`)
- Subtitle: `--title-text` defaults to `N3レベル日本語ポッドキャスト`
- Waveform: purple/cyan, at y=1535
- `--compress`: also generates `podcast_tg.mp4` (540p, ~24MB for Telegram)

## Key Parameters

| Parameter | Value | Notes |
|-----------|-------|-------|
| Video size | 1080×1920 | 9:16 vertical |
| Title y | 390 | Adjustable via `--title-y` |
| Subtitle y | title_y + 100 | Auto-calculated |
| Waveform y | 1535 | Fixed |
| Subtitle margin-ja | 500 | From bottom edge |
| Subtitle margin-zh | 550 | Below JA line |
| TTS voice A | ja-JP-KeitaNeural | Male host |
| TTS voice B | ja-JP-NanamiNeural | Female host |
| Font | NotoSansCJK-Regular.ttc | `/usr/share/fonts/opentype/noto/` |

## Script Format Rules

- **No self-introduction**: Script starts immediately with topic
- **No speaker names**: Only `A：「...」` and `B：「...」`
- **N3 level**: Explain difficult words inline
- **Natural conversation**: Use `そうですね`、`えー`、`なるほど` etc.
- Line format: `A：「sentence」` or `B：「sentence」`

## Episode Output Structure

```
output/epXX/
├── script.json          # Initial script
├── script_final.json    # Extended/final script
├── epXX.mp3             # Raw concatenated audio
├── epXX_fixed.mp3       # Re-encoded audio (fixes DTS issues)
├── subtitle.ass         # Bilingual ASS subtitles
├── podcast.mp4          # 1080p final video
└── podcast_tg.mp4       # 540p Telegram preview (~24MB)
```

## Xiaohongshu Post Template

After generating episode, create XHS post:

```
标题: 日语听力 | [主题] N3日本語で学ぼう！

正文:
[日语金句 1-2行]

N3日语，XX分钟自然对话

◆ 本期5个重点单词
・単語（よみ）＝ 中文意思

◆ 本期5个重点语法
・〜文型 ＝ 用法说明

Hashtag: #日语学习 #日语N3 #日语听力 #日语播客 #日本語 #[话题tag] #語言學習 #N3备考
```

## Reference

See `references/workflow.md` for detailed step-by-step guide with troubleshooting tips.
