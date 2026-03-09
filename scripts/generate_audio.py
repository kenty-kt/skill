#!/usr/bin/env python3
"""
Generate TTS audio from podcast script using edge-tts.
Usage: python3 generate_audio.py --script <script_final.json> --episode <ep_id>
"""

import json
import asyncio
import os
import re
import subprocess
import sys
import argparse

VOICE_A = "ja-JP-KeitaNeural"   # Male
VOICE_B = "ja-JP-NanamiNeural"  # Female
SILENCE_SEC = 0.4


async def generate_lines(lines: list, episode_id: str) -> list:
    try:
        import edge_tts
    except ImportError:
        print("Installing edge-tts...", file=sys.stderr)
        subprocess.run([sys.executable, "-m", "pip", "install", "edge-tts", "-q"], check=True)
        import edge_tts

    tmpdir = f"/tmp/{episode_id}_lines"
    os.makedirs(tmpdir, exist_ok=True)
    files = []

    for i, line in enumerate(lines):
        m = re.match(r'([AB])：[「"](.+?)[」"]?\s*$', line)
        if not m:
            m = re.match(r'([AB])：[「"](.+)', line)
        if not m:
            continue
        speaker, text = m.group(1), m.group(2).rstrip('」"')
        voice = VOICE_A if speaker == 'A' else VOICE_B
        outf = f"{tmpdir}/line_{i:04d}.mp3"
        try:
            comm = edge_tts.Communicate(text, voice)
            await comm.save(outf)
            files.append(outf)
        except Exception as e:
            print(f"  Error line {i}: {e}", file=sys.stderr)

        if (i + 1) % 25 == 0:
            print(f"  {i+1}/{len(lines)} lines done", file=sys.stderr)

    return files


def concatenate_audio(files: list, episode_id: str) -> str:
    sil_path = f"/tmp/sil_{episode_id}.mp3"
    subprocess.run([
        "ffmpeg", "-f", "lavfi", "-i",
        "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-t", str(SILENCE_SEC), "-q:a", "9", "-acodec", "libmp3lame",
        sil_path, "-y", "-loglevel", "quiet"
    ], check=True)

    concat_list = f"/tmp/concat_{episode_id}.txt"
    with open(concat_list, 'w') as f:
        for ff in files:
            f.write(f"file '{ff}'\n")
            f.write(f"file '{sil_path}'\n")

    raw_mp3 = f"output/{episode_id}/{episode_id}.mp3"
    fixed_mp3 = f"output/{episode_id}/{episode_id}_fixed.mp3"

    subprocess.run([
        "ffmpeg", "-f", "concat", "-safe", "0",
        "-i", concat_list, "-c", "copy",
        raw_mp3, "-y", "-loglevel", "quiet"
    ], check=True)

    subprocess.run([
        "ffmpeg", "-i", raw_mp3,
        "-ar", "44100", "-ac", "2",
        fixed_mp3, "-y", "-loglevel", "quiet"
    ], check=True)

    result = subprocess.run([
        "ffprobe", "-v", "quiet", "-show_entries", "format=duration",
        "-of", "csv=p=0", fixed_mp3
    ], capture_output=True, text=True)
    duration = float(result.stdout.strip())
    size_kb = os.path.getsize(fixed_mp3) // 1024
    print(f"Audio: {int(duration//60)}m{int(duration%60)}s | {size_kb}KB → {fixed_mp3}", file=sys.stderr)
    return fixed_mp3


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", required=True)
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()

    with open(args.script, encoding='utf-8') as f:
        data = json.load(f)

    lines = [l.strip() for l in data['script'].split('\n') if l.strip()]
    print(f"Total: {len(lines)} lines", file=sys.stderr)

    os.makedirs(f"output/{args.episode}", exist_ok=True)
    files = asyncio.run(generate_lines(lines, args.episode))
    print(f"Generated {len(files)} audio files", file=sys.stderr)
    concatenate_audio(files, args.episode)
