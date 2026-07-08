#!/usr/bin/env python3
"""Retry the three big oMLX models for the sprechen-cloze task, with 507 backoff."""
import json
import re
import time
import urllib.request
import urllib.error

BASE = "http://localhost:8000"
KEY = "1234"
SRC = "/Users/noiv/Projects/LLMTests/sprechen_without.txt"

# smallest projected footprint first
MODELS = [
    ("Qwen3.5-27B-Claude-4.6-Opus-Distilled-MLX-4bit",  "qwen3.5-27b-distill", 100),
    ("Qwen3-Coder-30B-A3B-Instruct-4bit-DWQ",           "qwen3-coder-30b",     100),
    ("Qwen3.6-35B-A3B-4bit",                            "qwen3.6-35b",          20),  # 2048 ctx
]

PROMPT = """You are given {n} German sentences, one per line. In each sentence one or two words have been masked with five dots (.....). Where a mask sits at the end of a sentence, the sentence-final period follows it, so you may see six dots.

Task: replace every ..... mask with a word of your choosing so that each sentence becomes grammatically correct, natural German. Constraint: you must NOT use the verb "sprechen" or any word with the same Wortstamm — nothing containing sprech-, sprich-, sprach-, spräch-, sproch-, Spruch, Gespräch or Sprache.

Output exactly the {n} completed sentences, in the same order, one per line. No numbering, no commentary, no code fences, no explanations.

Sentences:
{lines}"""


def api(path, body=None, timeout=1800):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
        method="POST" if body is not None or path.endswith(("/unload", "/load")) else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def unload_all():
    try:
        models = api("/admin/api/models")
        loaded = [m["id"] for m in models if m.get("loaded")] if isinstance(models, list) else []
        for mid in loaded:
            api(f"/admin/api/models/{mid}/unload")
            print(f"  unloaded {mid}", flush=True)
    except Exception as e:
        print(f"  unload_all: {e!r}", flush=True)


def call(model, lines, retries=8):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT.format(n=len(lines), lines="\n".join(lines))}],
        "temperature": 0.3,
        "max_tokens": 3000,
    }
    for attempt in range(retries):
        try:
            data = api("/v1/chat/completions", body)
            return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code == 507 and attempt < retries - 1:
                wait = 45
                print(f"  507 for {model}, retry {attempt + 1}/{retries} in {wait}s", flush=True)
                unload_all()
                time.sleep(wait)
                continue
            raise


def clean(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    out = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("```"):
            continue
        out.append(re.sub(r"^\d+[.)]\s*", "", ln))
    return out


def main():
    src = [l for l in open(SRC, encoding="utf-8").read().splitlines() if l.strip()]
    for model, suffix, chunk in MODELS:
        dst = f"/Users/noiv/Projects/LLMTests/sprechen_replaced_{suffix}.txt"
        t0 = time.time()
        try:
            unload_all()   # start each model with an empty pool
            result = []
            for i in range(0, len(src), chunk):
                result.extend(clean(call(model, src[i:i + chunk])))
                if chunk < len(src):
                    print(f"  {model}: chunk {i // chunk + 1}/{(len(src) + chunk - 1) // chunk}", flush=True)
            with open(dst, "w", encoding="utf-8") as f:
                f.write("\n".join(result) + "\n")
            print(f"OK   {model}: {len(result)} lines in {time.time() - t0:.0f}s -> {dst}", flush=True)
        except Exception as e:
            print(f"FAIL {model}: {e!r} after {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
