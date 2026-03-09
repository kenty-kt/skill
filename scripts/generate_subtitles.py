#!/usr/bin/env python3
"""
Generate subtitle ASS file with Japanese + Chinese translations.
Usage: python3 generate_subtitles.py --script <script_final.json> --episode <ep_id>
"""

import json
import re
import subprocess
import os
import sys
import argparse
import anthropic


def get_duration(path: str) -> float:
    r = subprocess.run([
        'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
        '-of', 'csv=p=0', path
    ], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except:
        return 0.4


def sec_to_ass(s: float) -> str:
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"


def generate_subtitles(script_path: str, episode_id: str, margin_v_ja: int = 500, margin_v_zh: int = 550) -> str:
    with open(script_path, encoding='utf-8') as f:
        data = json.load(f)

    lines = [l.strip() for l in data['script'].split('\n') if l.strip()]

    # Parse lines
    parsed = []
    for i, line in enumerate(lines):
        m = re.match(r'([AB])：[「"](.+?)[」"]?\s*$', line)
        if not m:
            m = re.match(r'([AB])：[「"](.+)', line)
        if not m:
            continue
        speaker, text = m.group(1), m.group(2).rstrip('」"')
        parsed.append({'idx': i, 'speaker': speaker, 'ja': text})

    print(f"Parsed {len(parsed)} lines", file=sys.stderr)

    # Translate to Chinese
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        env_file = os.path.join(os.path.dirname(__file__), "../../../.env")
        if os.path.exists(env_file):
            for row in open(env_file):
                if row.startswith("ANTHROPIC_API_KEY="):
                    api_key = row.split("=", 1)[1].strip()

    client = anthropic.Anthropic(api_key=api_key)
    ja_texts = [p['ja'] for p in parsed]
    batch = '\n'.join([f"{i+1}. {t}" for i, t in enumerate(ja_texts)])

    print("Translating...", file=sys.stderr)
    msg = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=6000,
        messages=[{"role": "user", "content": f"将以下日语句子逐一翻译成中文（简体），每行格式：序号. 中文翻译。保持口语自然。\n\n{batch}"}]
    )

    zh_lines = {}
    for row in msg.content[0].text.strip().split('\n'):
        m2 = re.match(r'(\d+)\.\s*(.+)', row.strip())
        if m2:
            zh_lines[int(m2.group(1)) - 1] = m2.group(2).strip()
    print(f"Got {len(zh_lines)} translations", file=sys.stderr)

    # Get timing from audio files
    tmpdir = f"/tmp/{episode_id}_lines"
    SIL = 0.4
    timings = []
    t = 0.0
    for j, p in enumerate(parsed):
        audio_path = f"{tmpdir}/line_{p['idx']:04d}.mp3"
        dur = get_duration(audio_path) if os.path.exists(audio_path) else 3.0
        timings.append({
            'start': t, 'end': t + dur,
            'ja': p['ja'], 'zh': zh_lines.get(j, ''),
            'speaker': p['speaker']
        })
        t += dur + SIL

    print(f"Total duration: {t:.1f}s ({t//60:.0f}m{t%60:.0f}s)", file=sys.stderr)

    # Generate ASS
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
Collisions: Normal

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: JA,NotoSansCJK,42,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,0,2,40,40,{margin_v_ja},1
Style: ZH,NotoSansCJK,34,&H00FFEE88,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,0,2,40,40,{margin_v_zh},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for seg in timings:
        s = sec_to_ass(seg['start'])
        e = sec_to_ass(seg['end'])
        ass += f"Dialogue: 0,{s},{e},JA,,0,0,0,,{seg['ja']}\n"
        if seg['zh']:
            ass += f"Dialogue: 0,{s},{e},ZH,,0,0,0,,{seg['zh']}\n"

    out_path = f"output/{episode_id}/subtitle.ass"
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(ass)
    print(f"ASS subtitle saved to {out_path}", file=sys.stderr)
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", required=True)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--margin-ja", type=int, default=500, help="Bottom margin for Japanese subtitle (px)")
    parser.add_argument("--margin-zh", type=int, default=550, help="Bottom margin for Chinese subtitle (px)")
    args = parser.parse_args()

    generate_subtitles(args.script, args.episode, args.margin_ja, args.margin_zh)
