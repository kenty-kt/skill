#!/usr/bin/env python3
"""
Render podcast video with background, waveform, title, and subtitles.
Usage: python3 render_video.py --audio <ep_fixed.mp3> --subtitle <subtitle.ass> --episode <ep_id> --title <title> [--subtitle-text <text>]
"""

import subprocess
import os
import sys
import argparse

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
DEFAULT_BG = "output/ep01_real/studio_bg.jpg"


def render_video(
    audio_path: str,
    episode_id: str,
    title: str,
    subtitle_text: str = "N3レベル日本語ポッドキャスト",
    ass_path: str = None,
    bg_path: str = None,
    title_y: int = 390,
    output_path: str = None,
) -> str:
    bg = bg_path or DEFAULT_BG
    if not os.path.exists(bg):
        print(f"Background not found: {bg}", file=sys.stderr)
        sys.exit(1)

    out = output_path or f"output/{episode_id}/podcast.mp4"
    subtitle_y = title_y + 100

    # Build filter chain
    filters = [
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[bg]",
        f"[1:a]showwaves=size=1000x140:mode=2:rate=25:colors=0x9966ff|0x44ccff[wave]",
        f"[bg][wave]overlay=40:1535[v1]",
        f"[v1]drawtext=fontfile='{FONT}':text='{title}':fontsize=72:fontcolor=white:x=(w-text_w)/2:y={title_y}:borderw=10:bordercolor=0xffcc00[v2]",
        f"[v2]drawtext=fontfile='{FONT}':text='{subtitle_text}':fontsize=34:fontcolor=white:x=(w-text_w)/2:y={subtitle_y}:borderw=4:bordercolor=0xffcc00@0.8[v3]",
    ]

    if ass_path and os.path.exists(ass_path):
        filters.append(f"[v3]subtitles='{ass_path}':fontsdir='/usr/share/fonts/opentype/noto'[vout]")
        map_video = "[vout]"
    else:
        # Rename last output
        filters[-1] = filters[-1].replace("[v3]", "[v3]").replace("[v3]", "[vout]") if "[v3]" in filters[-1] else filters[-1]
        filters.append(f"[v3]null[vout]")
        map_video = "[vout]"

    filter_str = ";\n    ".join(filters)

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", "25", "-i", bg,
        "-i", audio_path,
        "-filter_complex", filter_str,
        "-map", map_video, "-map", "1:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "22",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        out, "-loglevel", "warning"
    ]

    print(f"Rendering {out}...", file=sys.stderr)
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print("ffmpeg failed!", file=sys.stderr)
        sys.exit(1)

    size_mb = os.path.getsize(out) / 1024 / 1024
    print(f"Done: {out} ({size_mb:.0f}MB)", file=sys.stderr)
    return out


def compress_for_telegram(input_path: str, output_path: str = None) -> str:
    out = output_path or input_path.replace(".mp4", "_tg.mp4")
    cmd = [
        "ffmpeg", "-i", input_path,
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35",
        "-vf", "scale=540:960",
        "-c:a", "aac", "-b:a", "96k",
        out, "-y", "-loglevel", "warning"
    ]
    subprocess.run(cmd, check=True)
    size_mb = os.path.getsize(out) / 1024 / 1024
    print(f"TG preview: {out} ({size_mb:.0f}MB)", file=sys.stderr)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", required=True)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--subtitle-text", default="N3レベル日本語ポッドキャスト")
    parser.add_argument("--ass", default=None, help="Path to ASS subtitle file")
    parser.add_argument("--bg", default=None, help="Background image path")
    parser.add_argument("--title-y", type=int, default=390)
    parser.add_argument("--compress", action="store_true", help="Also create Telegram-compressed version")
    args = parser.parse_args()

    out = render_video(
        audio_path=args.audio,
        episode_id=args.episode,
        title=args.title,
        subtitle_text=args.subtitle_text,
        ass_path=args.ass,
        bg_path=args.bg,
        title_y=args.title_y,
    )

    if args.compress:
        compress_for_telegram(out)
