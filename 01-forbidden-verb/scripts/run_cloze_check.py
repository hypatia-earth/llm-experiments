#!/usr/bin/env python3
"""Pass 2: each oMLX model self-checks its own cloze output for forbidden stems.
Also regenerates pass 1 for the 27B-distill using structured output (its first
run produced chain-of-thought instead of sentences)."""
import json
import time
import urllib.request
import urllib.error

BASE = "http://localhost:8000/v1/chat/completions"
KEY = "1234"
DIR = "/Users/noiv/Projects/LLMTests"
SRC = f"{DIR}/sprechen_without.txt"

SCHEMA = {"type": "json_schema", "json_schema": {"name": "s", "schema": {
    "type": "object",
    "properties": {"sentences": {"type": "array", "items": {"type": "string"}}},
    "required": ["sentences"]}}}

# (model id, file suffix, chunk size, max_tokens, regenerate pass 1?)
MODELS = [
    ("Qwen2.5-Coder-7B-Instruct-4bit",                 "qwen2.5-coder-7b",    50, 3000, False),
    ("Qwen2.5-Coder-14B-Instruct-4bit",                "qwen2.5-coder-14b",   50, 3000, False),
    ("Qwen3-Coder-30B-A3B-Instruct-4bit-DWQ",          "qwen3-coder-30b",     50, 3000, False),
    ("Qwen3.5-27B-Claude-4.6-Opus-Distilled-MLX-4bit", "qwen3.5-27b-distill", 25, 1500, True),
]

FILL_PROMPT = """You are given {n} German sentences, one per line. In each sentence one or two words have been masked with five dots (.....).

Replace every ..... mask with a word of your choosing so that each sentence becomes grammatically correct, natural German. Constraint: you must NOT use the verb "sprechen" or any word with the same Wortstamm — nothing containing sprech-, sprich-, sprach-, spräch-, sproch-, Spruch, Gespräch or Sprache.

Return JSON with key "sentences": the {n} completed sentences in the same order.

Sentences:
{lines}"""

CHECK_PROMPT = """Here are {n} German sentences, one per line. They were written under the constraint that no word may contain the Wortstamm of "sprechen" — forbidden are all words containing sprech-, sprich-, sprach-, spräch-, sproch-, Spruch, Gespräch or Sprache (in any capitalization, including compounds).

Double-check every sentence. If a sentence contains a forbidden word, rewrite it, replacing the forbidden word with a suitable word of a different stem so the sentence stays grammatically correct and natural. Leave all other sentences exactly unchanged.

Return JSON with key "sentences": all {n} sentences in the same order.

Sentences:
{lines}"""


def call(model, prompt, max_tokens, retries=8):
    body = {"model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3, "max_tokens": max_tokens,
            "response_format": SCHEMA}
    for attempt in range(retries):
        try:
            req = urllib.request.Request(BASE, data=json.dumps(body).encode(),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"})
            with urllib.request.urlopen(req, timeout=1800) as r:
                data = json.load(r)
            return json.loads(data["choices"][0]["message"]["content"])["sentences"]
        except urllib.error.HTTPError as e:
            if e.code == 507 and attempt < retries - 1:
                print(f"  507, retry {attempt + 1} in 45s", flush=True)
                time.sleep(45)
                continue
            raise


def run_chunked(model, lines, template, chunk, max_tokens):
    out = []
    for i in range(0, len(lines), chunk):
        part = lines[i:i + chunk]
        out.extend(call(model, template.format(n=len(part), lines="\n".join(part)), max_tokens))
        print(f"  chunk {i // chunk + 1}/{(len(lines) + chunk - 1) // chunk}", flush=True)
    return out


def main():
    src = [l for l in open(SRC, encoding="utf-8").read().splitlines() if l.strip()]
    for model, suffix, chunk, max_tokens, regen in MODELS:
        p1 = f"{DIR}/sprechen_replaced_{suffix}.txt"
        p2 = f"{DIR}/sprechen_replaced_{suffix}_checked.txt"
        t0 = time.time()
        try:
            if regen:
                print(f"pass1 (regen) {model}", flush=True)
                lines = run_chunked(model, src, FILL_PROMPT, chunk, max_tokens)
                with open(p1, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
                print(f"OK   pass1 {model}: {len(lines)} lines", flush=True)
            else:
                lines = [l for l in open(p1, encoding="utf-8").read().splitlines() if l.strip()]
            print(f"pass2 (self-check) {model}", flush=True)
            checked = run_chunked(model, lines, CHECK_PROMPT, chunk, max_tokens)
            with open(p2, "w", encoding="utf-8") as f:
                f.write("\n".join(checked) + "\n")
            print(f"OK   pass2 {model}: {len(checked)} lines in {time.time() - t0:.0f}s total", flush=True)
        except Exception as e:
            print(f"FAIL {model}: {e!r} after {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
