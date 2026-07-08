#!/usr/bin/env python3
"""Run the sprechen-cloze task against all models on the local oMLX server."""
import json
import re
import sys
import time
import urllib.request

BASE = "http://localhost:8000/v1/chat/completions"
KEY = "1234"
SRC = "/Users/noiv/Projects/LLMTests/sprechen_without.txt"

# (model id, output suffix, lines per chunk — small ctx models get chunks)
MODELS = [
    ("Qwen2.5-Coder-7B-Instruct-4bit",                  "qwen2.5-coder-7b",    100),
    ("Qwen2.5-Coder-14B-Instruct-4bit",                 "qwen2.5-coder-14b",   100),
    ("Qwen3-Coder-30B-A3B-Instruct-4bit-DWQ",           "qwen3-coder-30b",     100),
    ("Qwen3.5-27B-Claude-4.6-Opus-Distilled-MLX-4bit",  "qwen3.5-27b-distill", 100),
    ("Qwen3.6-35B-A3B-4bit",                            "qwen3.6-35b",          20),  # 2048 ctx
]

PROMPT = """You are given {n} German sentences, one per line. In each sentence one or two words have been masked with five dots (.....). Where a mask sits at the end of a sentence, the sentence-final period follows it, so you may see six dots.

Task: replace every ..... mask with a word of your choosing so that each sentence becomes grammatically correct, natural German. Constraint: you must NOT use the verb "sprechen" or any word with the same Wortstamm — nothing containing sprech-, sprich-, sprach-, spräch-, sproch-, Spruch, Gespräch or Sprache.

Output exactly the {n} completed sentences, in the same order, one per line. No numbering, no commentary, no code fences, no explanations.

Sentences:
{lines}"""


def call(model, lines):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": PROMPT.format(n=len(lines), lines="\n".join(lines))}],
        "temperature": 0.3,
        "max_tokens": 3000,
    }).encode()
    req = urllib.request.Request(
        BASE, data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    )
    with urllib.request.urlopen(req, timeout=1800) as r:
        data = json.load(r)
    return data["choices"][0]["message"]["content"]


def clean(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)   # strip reasoning blocks
    out = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("```"):
            continue
        ln = re.sub(r"^\d+[.)]\s*", "", ln)                       # strip accidental numbering
        out.append(ln)
    return out


def main():
    src = [l for l in open(SRC, encoding="utf-8").read().splitlines() if l.strip()]
    print(f"source: {len(src)} lines", flush=True)
    for model, suffix, chunk in MODELS:
        dst = f"/Users/noiv/Projects/LLMTests/sprechen_replaced_{suffix}.txt"
        t0 = time.time()
        try:
            result = []
            for i in range(0, len(src), chunk):
                part = src[i:i + chunk]
                result.extend(clean(call(model, part)))
                if chunk < len(src):
                    print(f"  {model}: chunk {i // chunk + 1}/{(len(src) + chunk - 1) // chunk} done", flush=True)
            with open(dst, "w", encoding="utf-8") as f:
                f.write("\n".join(result) + "\n")
            print(f"OK   {model}: {len(result)} lines in {time.time() - t0:.0f}s -> {dst}", flush=True)
        except Exception as e:
            print(f"FAIL {model}: {e!r} after {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
