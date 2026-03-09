#!/usr/bin/env python3
"""
Generate Japanese podcast script from transcript using Claude API.
Usage: python3 generate_script.py --transcript <file> --episode <ep_id> [--lines 115]
"""

import anthropic
import json
import re
import os
import sys
import argparse

def generate_script(transcript: str, episode_id: str, target_lines: int = 115) -> dict:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        env_file = os.path.join(os.path.dirname(__file__), "../../../.env")
        if os.path.exists(env_file):
            for line in open(env_file):
                if line.startswith("ANTHROPIC_API_KEY="):
                    api_key = line.split("=", 1)[1].strip()
    
    client = anthropic.Anthropic(api_key=api_key)
    
    prompt = f"""以下の日本語動画トランスクリプトを基に、N3レベルポッドキャスト脚本を作成してください。

【ルール】
- 自己紹介・名前紹介なし、最初のセリフからすぐ本題へ
- A・Bの2人の会話形式、セリフは「A：「...」」または「B：「...」」のみ
- 目標：{target_lines}行（約15分）
- N3レベル：難語は必ず簡単な言葉で説明する
- 自然な相槌・驚き・確認を多用

【トランスクリプト】
{transcript}

JSONで返す：
{{
  "title": "タイトル",
  "subtitle": "N3レベル日本語ポッドキャスト",
  "duration_estimate": "約XX分",
  "script": "A：「...」\\nB：「...」\\n...",
  "vocabulary_notes": [{{"word": "...", "reading": "...", "meaning": "..."}}]
}}"""

    msg = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=8000,
        messages=[{"role": "user", "content": prompt}]
    )

    text = msg.content[0].text
    m = re.search(r'\{.*\}', text, re.DOTALL)
    if not m:
        raise ValueError(f"No JSON found in response: {text[:200]}")
    
    data = json.loads(m.group())
    lines = [l for l in data['script'].split('\n') if l.strip()]
    print(f"Generated {len(lines)} lines", file=sys.stderr)
    
    os.makedirs(f"output/{episode_id}", exist_ok=True)
    out_path = f"output/{episode_id}/script.json"
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Saved to {out_path}", file=sys.stderr)
    return data


def extend_script(data: dict, episode_id: str, additional_content: str, target_add: int = 30) -> dict:
    """Extend an existing script with more lines."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        env_file = os.path.join(os.path.dirname(__file__), "../../../.env")
        if os.path.exists(env_file):
            for line in open(env_file):
                if line.startswith("ANTHROPIC_API_KEY="):
                    api_key = line.split("=", 1)[1].strip()
    
    client = anthropic.Anthropic(api_key=api_key)
    
    lines = [l for l in data['script'].split('\n') if l.strip()]
    last8 = '\n'.join(lines[-8:])
    
    prompt = f"""日本語ポッドキャスト脚本の追加。自己紹介なし・名前なし・A/B形式。

以下の内容で{target_add}〜{target_add+10}行追加してください：
{additional_content}

【直前の会話】
{last8}

追加部分のみJSON：{{"additional": "A：「...」\\nB：「...」\\n..."}}"""

    msg = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=6000,
        messages=[{"role": "user", "content": prompt}]
    )

    text = msg.content[0].text
    m = re.search(r'\{.*\}', text, re.DOTALL)
    if not m:
        raise ValueError(f"No JSON found: {text[:200]}")
    
    add = json.loads(m.group())
    full = data['script'] + '\n' + add['additional']
    data['script'] = full
    total = len([l for l in full.split('\n') if l.strip()])
    print(f"Extended to {total} lines (~{total*8//60}min)", file=sys.stderr)
    
    out_path = f"output/{episode_id}/script_final.json"
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--transcript", required=True)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--lines", type=int, default=115)
    args = parser.parse_args()
    
    with open(args.transcript, encoding='utf-8') as f:
        transcript = f.read()
    
    generate_script(transcript, args.episode, args.lines)
