# LLM Experiments

Small, hands-on experiments probing how language models behave at their edges — constraint-keeping, self-knowledge, calibration. Run on one evening-per-topic cadence with Claude models (Opus 4.8, Sonnet 4.6, Haiku 4.5, Fable 5) and local MLX models on a 24 GB Mac (oMLX server).

Each experiment folder is self-contained: `data/` (inputs), `scripts/` (runners), `outcome/` (raw results), plus a README with the story.

| # | Experiment | Question | Headline result |
|---|---|---|---|
| [01](01-forbidden-verb/) | **Forbidden Verb** | Can a model fill cloze blanks without using the banned word the instruction itself mentions? | Claude family: ~0 violations. Local coders: up to 89/100 — and their self-checks miss most of it. Full writeup in [01-forbidden-verb/README.md](01-forbidden-verb/README.md). |
| [02](02-authorship/) | **Authorship** | "Did you write this sentence?" — blind vs. with episodic memory | Blind models: zero false claims. Resumed agents: perfect 3/3 self-recognition — one even correctly overruled the answer key. |
| [03](03-everwrote/) | **Ever-Wrote** | "Did you EVER write this exact sentence — as any instance?" | Population-statistical reasoning appears: all models claim famous quotes, none claim fabrications; altered quotes split them. |
| [04](04-split-hunter/) | **Split Hunter** | Which sentences make the four Claudes disagree about their own authorship? | 48 stable 2/2-splits mined by a generate→screen→retest workflow; 0–10 rescoring reveals hidden YES/NO chasms (gap 8.0) and that Haiku's self varies per instance. Interactive map in `viz/`. |

## Notes

- Experiments 02–03 were driven conversationally (agents spawned from a Claude Code session); they have no `scripts/`.
- `04-split-hunter/viz/index.html` is a self-contained zoomable confidence map — open it in any browser. Rebuild with `python3 viz/build_viz.py` after new data.
- Local-model scripts in `01/scripts/` expect an oMLX server on `localhost:8000`; they are kept as a record of what ran.

*July 2026 · hypatia.earth*
