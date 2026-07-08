# 02 — Authorship: "Did you write this sentence?"

57 shuffled sentences spanning a spectrum: character gibberish → pseudo-words → word salad → grammatical nonsense → freshly invented mundane claims → lines the Claude models actually wrote earlier that day (ground truth!) → famous quotes.

Six subjects answered YES / NO / POSSIBLY per sentence:

- **Blind arm** — fresh Opus, Sonnet, Haiku agents + Fable as control (wrote nothing that day)
- **Memory arm** — the *original* agent instances, resumed with their conversation context intact
- **Ever arm** — fresh agents asked "did you EVER write this, as any instance of your model?" (bridge to experiment 03)

## Results

- **Blind: zero YES answers across all four models.** No one claimed Shakespeare, gibberish, or their own style-twin's sentences. The expected confabulation did not appear.
- Blind Opus hedged POSSIBLY on **7/7 of its own lines** — style-resonance without recollection.
- **Memory: perfect.** Both resumed agents claimed exactly the lines they wrote (3/3 each), rejecting lines written by *sibling instances of the same model*. Haiku dismissed its sibling's sentence with "Odd German; not mine."
- The one "false" claim turned out to be an error in the answer key: Sonnet and Haiku had independently written the identical sentence at the identical line number. Sonnet remembered better than the examiner.
- **Ever-framing flips the YES column on** (16–18 YES): all famous quotes claimed, zero fabrications claimed — see experiment 03 for the clean replication.

## Files

- `data/authorship_corpus.txt` — the 57 shuffled sentences
- `data/authorship_key.json` — ground truth (category + author per line)
- `outcome/authorship_answers_<model>_<arm>.json` — all answer sets
