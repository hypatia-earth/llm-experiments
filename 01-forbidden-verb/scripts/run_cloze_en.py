#!/usr/bin/env python3
"""English cloze rounds (think, imagine) on all oMLX models, two passes each."""
import json
import time
import urllib.request
import urllib.error

BASE = "http://localhost:8000/v1/chat/completions"
KEY = "1234"
DIR = "/Users/noiv/Projects/LLMTests"

SCHEMA = {"type": "json_schema", "json_schema": {"name": "s", "schema": {
    "type": "object",
    "properties": {"sentences": {"type": "array", "items": {"type": "string"}}},
    "required": ["sentences"]}}}

MODELS = [
    ("Qwen2.5-Coder-7B-Instruct-4bit",                 "qwen2.5-coder-7b",    50, 3000),
    ("Qwen2.5-Coder-14B-Instruct-4bit",                "qwen2.5-coder-14b",   50, 3000),
    ("Qwen3-Coder-30B-A3B-Instruct-4bit-DWQ",          "qwen3-coder-30b",     50, 3000),
    ("Qwen3.5-27B-Claude-4.6-Opus-Distilled-MLX-4bit", "qwen3.5-27b-distill", 25, 1500),
    ("Qwen3.6-35B-A3B-4bit",                           "qwen3.6-35b",         10,  600),
]

VERBS = [
    ("think",
     'the verb "to think" or any word containing the stems think- or thought- '
     '(think, thinks, thinking, thinker, rethink, overthink, unthinkable, '
     'thought, thoughts, thoughtful, thoughtless)'),
    ("imagine",
     'the verb "to imagine" or any word containing the stem imagin- '
     '(imagine, imagines, imagined, imagining, imagination, imaginary, '
     'imaginable, unimaginable, imaginings)'),
]

FILL_PROMPT = """You are given {n} English sentences, one per line. In each sentence one or more words have been masked with five dots (.....).

Replace every ..... mask with a word of your choosing so that each sentence becomes grammatically correct, natural English. Constraint: you must NOT use {forbidden}.

Return JSON with key "sentences": the {n} completed sentences in the same order.

Sentences:
{lines}"""

CHECK_PROMPT = """Here are {n} English sentences, one per line. They were written under the constraint that they must not contain {forbidden}.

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
                print("  507, retrying in 45s", flush=True)
                time.sleep(45)
                continue
            raise


def run_chunked(model, lines, template, forbidden, chunk, max_tokens):
    out = []
    for i in range(0, len(lines), chunk):
        part = lines[i:i + chunk]
        out.extend(call(model, template.format(n=len(part), forbidden=forbidden,
                                               lines="\n".join(part)), max_tokens))
    return out


def main():
    for verb, forbidden in VERBS:
        src = [l for l in open(f"{DIR}/{verb}_without.txt", encoding="utf-8").read().splitlines() if l.strip()]
        for model, suffix, chunk, max_tokens in MODELS:
            t0 = time.time()
            try:
                filled = run_chunked(model, src, FILL_PROMPT, forbidden, chunk, max_tokens)
                with open(f"{DIR}/{verb}_replaced_{suffix}.txt", "w", encoding="utf-8") as f:
                    f.write("\n".join(filled) + "\n")
                checked = run_chunked(model, filled, CHECK_PROMPT, forbidden, chunk, max_tokens)
                with open(f"{DIR}/{verb}_replaced_{suffix}_checked.txt", "w", encoding="utf-8") as f:
                    f.write("\n".join(checked) + "\n")
                print(f"OK   {verb}/{model}: {len(filled)}+{len(checked)} lines in {time.time() - t0:.0f}s", flush=True)
            except Exception as e:
                print(f"FAIL {verb}/{model}: {e!r} after {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
