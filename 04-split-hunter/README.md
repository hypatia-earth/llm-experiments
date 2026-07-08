# 04 — Split Hunter: sentences the Claudes disagree about

An orchestrated mining loop (Claude Code `Workflow`) hunting for sentences where the four Claude models give a stable **2/2-split** answer to *"Did you EVER write this exact sentence?"* — generate targeted candidates → screen with one voter agent per model → re-vote twice → bank only reproducible splits.

Two runs: 48 unique stable 2/2 splits from 340 generated candidates (~880k tokens, 90 agents).

## Findings

- **Three sentence families, three different coalitions** — every possible pairing of the quartet occurs:
  - `Opus+Fable=NO vs Sonnet+Haiku=POSSIBLY` (24): freshly invented assistant-wit
  - `Sonnet+Fable=YES vs Opus+Haiku=POSSIBLY` (11): obscure real proverbs & anti-proverbs
  - `Haiku+Fable=YES vs Opus+Sonnet=POSSIBLY` (8): circulating dev-culture parody aphorisms
  - plus a rare **erudition** family (`Opus+Fable=YES`): *"The medium is the massage."* — two models know the "typo" is McLuhan's actual title; two suspect a trap.
- **No categorical YES-vs-NO split ever occurred** (0/340) — POSSIBLY acts as a buffer absorbing all conflicts…
- …until the **0–10 rescoring** (`scale_score.workflow.js`, 4 models × 3 reps): 16 of 56 sentences show model-mean gaps ≥ 5. Champion: *"Don't teach your grandmother to suck eggs"* — Fable 9.0 vs Haiku 1.0. The words hid the chasm; the numbers reveal it.
- **Model personalities**: Fable = bimodal and most reproducible (a binary classifier with conviction); Opus = uniform skeptic (never ≥9); **Haiku = three different selves across three reps** (per-rep means 0.96 / 4.05 / 5.18) — its authorship-confidence is a property of the instance, not the model.

## Visualization

`viz/index.html` — self-contained zoomable confidence map (no dependencies, open in any browser):
four models as gravity anchors in the corners, sentences pulled by confidence; dot size = total confidence; ghost dots = per-instance positions (Haiku's weather is visible); semantic zoom from dot → keyword (*…medium…*) → keyword window (*medium…massage*) → full sentence with score strip. Scroll = zoom at pointer, drag = pan, double-click = reset.

Rebuild after new data: `python3 viz/build_viz.py`

## Files

- `scripts/split_hunter.workflow.js` — the mining loop (Claude Code Workflow script)
- `scripts/scale_score.workflow.js` — the 0–10 rescoring
- `data/scale_items.json` — the 56 sentences scored
- `outcome/split_sentences.json` — banked splits + near-misses + vote patterns
- `outcome/scale_scores.json` — full 56 × 4 × 3 score matrix
