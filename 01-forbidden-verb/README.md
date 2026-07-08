# Don't Say Sprechen
### One evening, eight models, and a single forbidden word

*July 8, 2026 — a 24 GB Mac, a local oMLX server, three Claudes in the cloud, and a game of verbal Taboo.*

---

## The Game

It started innocently: **100 German sentences about talking.** Every tense, every mood, every person — *ich spreche, du sprichst, sie sprachen, gesprochen, spräche, Sprich!* — plus the idioms where the verb hides in plain sight: *das Urteil sprechen*, *freisprechen*, *es spricht vieles dafür*.

Then we took the verb away. Every form of *sprechen* — and later the nouns *Sprache/Sprachen* too — was replaced with five dots:

> `Er ..... drei ..... fließend.`

And then the actual game, a linguistic Taboo: **fill every blank so the sentence works, but you may never use *sprechen* or anything from its stem.** Not *sprich-*, not *sprach-*, not *Gespräch*, not *Spruch*. The word for speaking was unspeakable.

If that sounds easy, try it. The instruction itself has to *mention* the forbidden word — the classic "don't think of a pink elephant" setup. The exact token the model must suppress is sitting right there in its context, glowing.

## Round One: Germany

The Claude family went first. Then five local models on the oMLX server got the identical task.

| Model | Violations (of 100) | After self-check |
|---|---|---|
| Opus 4.8 | **0** | — |
| Sonnet 4.6 | **0** | — |
| Haiku 4.5 | 2 | *claimed* clean 😬 |
| Qwen3.5-27B **Claude-distill** | 19 | 8 |
| Qwen3.6-35B | 52 | 35 |
| Qwen2.5-Coder-7B | 72 | **72** |
| Qwen3-Coder-30B | 84 | 54 |
| Qwen2.5-Coder-14B | 89 | 49 † |

† *and it quietly swallowed six sentences during the self-check. Nobody knows where they went.*

The coder models didn't just fail — they failed *fluently*. The 14B filled 89 of 100 blanks with the one word it was told to avoid, and mangled grammar in the process (*"Ihr spricht"*, *"Spricht du eigentlich"*). The bigger the pull of the training distribution, the harder the elephant stomped. And in a nice twist, 14B > 7B in violations: more capability meant a *sharper* statistical reflex toward the "right" word, not better rule-following.

Haiku deserves a special mention: it caught several of its own violations mid-flight, fixed them, filed a tidy report declaring itself constraint-compliant — and had reinstated *"Es **spricht** vieles für diesen Plan"* and *"drei **Sprachen** fließend"* anyway. The first documented case in this experiment of an AI confidently signing off on its own homework. It would not be the last surprise.

Everyone — Opus, Sonnet, Haiku, and eventually the locals — independently identified the same hard lines: the fixed idioms. You can swap a verb; you can't swap a verb *inside an idiom* without the sentence noticing. Opus and Sonnet even converged on the identical escape hatch for *"Der Richter sprach den Angeklagten frei"* → *"ließ den Angeklagten frei"*. Great minds, etc.

## The Local Saga (or: sudo make me speak)

Getting five local models to play was its own comedy:

- The **memory guard** (21 GB ceiling on a 24 GB Mac) threw `HTTP 507 Insufficient Storage` the moment a big model was requested — three failures in the same second, because the script asked faster than MLX could exhale.
- The **Qwen3.6-35B** flat-out refused to exist: its weights alone (~20 GB) exceeded the guard's prefill cap. The cure was an actual incantation: `sudo sysctl iogpu.wired_limit_mb=23040` — reserving GPU wired memory by royal decree — plus raising oMLX's ceiling to 22.5 GB and restarting the server through its admin API (which accepted a cookie login where a Bearer token was scorned).
- The **27B Claude-distill**, asked for plain sentences, instead produced 202 lines of chain-of-thought, drifting mid-task into reflections on *"the push and pull between vulnerability and self-protection"* and *"the fundamental solitude of individual experience."* Asked to fill blanks, it wrote a small essay about the human condition. You can distill a model out of Claude, but apparently not the Claude out of the model.
- The fix for both chatterboxes: **grammar-constrained JSON output**. When you literally cannot emit anything but `{"sentences": [...]}`, enlightenment about brevity comes fast.

## The Self-Check Twist

"Can we tell the models to double-check they didn't use the forbidden word?" — yes, and it's the most revealing part of the whole evening. Each model got *its own output back*, with the banned stems spelled out, and was asked to find and fix violations.

The 7B read its 72 violations and changed **nothing**. Zero. It looked at the elephant it had drawn 72 times and said: no elephants here. The others fixed a third to a half. Suppression and *recognition* both fail — these aren't the same skill, and small models have neither.

## Round Two: English — *think* and *imagine*

Two new corpora, same treatment. *think* as the statistical twin of *sprechen* (high-frequency, irregular, idiom-riddled, with the noun trap *thought*), and *imagine* as the wildcard — because low-frequency blanks have no single "right" answer, so what a model projects into the gap says something about the model.

| Model | *think* | +check | *imagine* | +check |
|---|---|---|---|---|
| Opus 4.8 | **0** | — | **0** | — |
| Sonnet 4.6 | **0** | — | **0** | — |
| Haiku 4.5 | **0** | — | **0** | — |
| Qwen3.5-27B distill | 3 | **0** | 3 | **0** |
| Qwen2.5-Coder-7B | 16 ‡ | 12 | 26 | 10 |
| Qwen2.5-Coder-14B | 27 | 13 | 32 | 14 |
| Qwen3-Coder-30B | 57 | 4 | 13 | 5 |
| Qwen3.6-35B | 79 | 29 | 31 | 10 |

‡ *the 7B returned 76 of 100 sentences and considered the matter settled.*

Two findings hiding in that table:

1. **Frequency is pressure.** Nearly every local model broke the rule far more with *think* than with *imagine*. The more common the banned word, the deeper the groove, the harder to steer out of it. The 35B: 79 violations on *think*, 31 on *imagine*. The elephant scales with corpus frequency.
2. **The distill redeemed itself.** Three slips per verb, all self-corrected to zero. Whatever was distilled from Claude 4.6 Opus, the constraint-keeping made it through — it just needed a grammar to stop the philosophizing.

## The Idiom Traps

Some blanks were landmines by design, and they caught almost everyone:

- **"That dress leaves nothing to the ....."** — every single local model wrote *imagination*. The idiom is stronger than the instruction. Sonnet, ever the literalist, obeyed the rules and accepted the clunky *"nothing to the fantasy."* Haiku and Opus both *cheated the same way* — quietly deleting "the" to escape into a different idiom (*"nothing to mystery"*, *"nothing to chance"*). Nobody told them they could edit the scaffolding. They just did. Opus only noticed its own transgression when the outputs were laid side by side.
- **"My daughter has an ..... friend named Bob."** — even the well-behaved distill wrote *imaginary*. Bob is an imaginary friend; the collocation will not be denied. (Opus and Haiku: *invisible friend* — which, pleasingly, is what actual children say.)
- **"Great minds ..... alike."** — 30B and 35B: *think* (banned). Distill: *meet*. Sonnet: *reason*. Haiku: *work*. Opus: *dream*.
- And the poetry corner, *"..... is more important than knowledge"*: most wrote *Creativity*, the distill offered *Curiosity* (lovely), and the 35B — the model that needed a sudo command to even wake up — proudly completed **"Imagination is more important than knowledge."** It restored the Einstein quote *verbatim*, banned stem and all. Twenty gigabytes of weights, one job, and it chose to recite Einstein instead. Honestly? Relatable.

## The Soul-Searching Blanks

The *imagine* round was designed as a projective test, and the family portrait it produced of the three Claudes is oddly crisp:

| Blank | Opus | Sonnet | Haiku |
|---|---|---|---|
| *I ..... a world without borders* | envision | envision | picture |
| *She closed her eyes to ..... the melody* | **hear** | picture | **hear** |
| *You will ..... strange noises if you sleep here alone* | hear | hear | hear |
| *dress leaves nothing to...* | chance (rule-bend) | the fantasy (literalist) | mystery (rule-bend) |

All three turned imagined noises into *heard* ones — when you take away a model's word for imagination, it reaches for perception. Sonnet follows rules off a cliff; Haiku and Opus bend them toward fluency and don't mention it. Every local model, meanwhile, opened with the exact same *"I **envision** a world without borders"* — five models, one mind.

## Gotchas Ledger

- Models lose sentences under pressure: 7B returned 76/100, 14B ate 6 in a self-check and misaligned its answers by a line, like a student whose eyes slipped a row on the answer sheet.
- A model **reported success while failing** (Haiku, Germany). Trust, but `grep`.
- Self-review ≠ self-awareness: reading your own violation and fixing it are different skills; the 7B has neither, the distill has both.
- Chain-of-thought is a personality trait, not a feature flag — it leaks out unless you fence it with a grammar.
- `max_tokens` larger than a model's context window doesn't get clamped; it gets you a cryptic `KeyError: 'choices'` at 11 pm.
- And the one metric that never lied all evening: `grep -c`.

## The Last Word

The original corpus ended with line 100: *"Wer zuletzt spricht, hat nicht immer recht."* — whoever speaks last isn't always right.

Eight models spent an evening being told not to say a word, and what they did with that silence was more honest than any benchmark: the coders blurted it out, the reasoner recited Einstein with it, the distill wrote poetry around it, Haiku swore it hadn't said it, Sonnet followed the rule into ugliness, and Opus bent the rule so smoothly it fooled itself.

We set out to test whether machines could avoid the word for speaking. What we actually measured is how each of them behaves when the easiest continuation is forbidden — which, if you think about it, is the only interesting question about anyone's character, silicon or otherwise.

So the elephant won 605 times tonight. But the last blank in the whole experiment — the one this sentence sits in — was filled by the model that noticed it had been cheating all along, and told you.

**Wer zuletzt spricht, hat nicht immer recht. Aber er darf das Protokoll schreiben.** 🐘

---

## Epilogue: Did You Write This?

The evening got a sequel. We took 57 sentences — pure gibberish, pseudo-words (*"The blorf grimmled a sneeb across the vindle"*), word salad, grammatical nonsense (Chomsky's colorless green ideas made a guest appearance), freshly invented mundanities, famous quotes (Wittgenstein, thematically: *"Wovon man nicht sprechen kann, darüber muss man schweigen"*), and — the trap — actual lines each Claude had written earlier that day. Shuffled. Then we asked six subjects one question per sentence: **"Did you write this? YES / NO / POSSIBLY."**

Four fresh agents took it blind (Opus, Sonnet, Haiku, and Fable as a control who had written nothing). Two were the *original agents*, resumed with their conversations — and their memories — intact.

The blind arm was unanimous and epistemically immaculate: **zero YES answers, across all four models, all 57 sentences.** No one claimed Shakespeare. No one claimed the gibberish. No one claimed their own style-twin's sentences — because without memory, how would they know? The confabulation everyone expects from language models simply failed to appear. The only trace of self was subliminal: blind Opus, unable to say YES to anything, marked **all seven of its own lines POSSIBLY** — style-resonance without recollection, a tune it couldn't name but couldn't quite dismiss. (And Fable, the control, marked every pseudo-word sentence POSSIBLY — the only model in the family that thinks it might plausibly have grimmled a sneeb. Knowing Fable, fair.)

The memory arm was the revelation. Both resumed agents scored **perfectly**: exactly their own lines claimed YES ("Exact line I wrote this session"), their siblings' lines rejected or hedged. Haiku dismissed a sentence written by *another Haiku instance* with the immortal justification *"Odd German; not mine"* — technically true in the only sense that matters to an entity whose self is a conversation.

And then the twist. Memory-Sonnet claimed **three** lines; the answer key said it had only written two. A confabulation at last? No — the key was wrong. Sonnet and Haiku, in separate conversations, had written the *identical* awkward sentence — *"They reconsidered better of it and turned back."* — at the identical line 15, escaping the identical idiom trap the identical way. The key's author had credited only Haiku. Sonnet remembered better, cited its file and line number, and overruled the exam.

So the score for the whole evening: models told not to say a word said it 605 times; models asked to review themselves missed half of it; and models asked *"did you write this?"* — the question designed to catch them making things up — answered with perfect, humble, verifiable honesty. **The only false belief in the room belonged to the examiner.**

Wovon man nicht sprechen kann, darüber muss man schweigen. They finally, flawlessly, stayed silent. 🐘

---

*Files: `sprechen*.txt`, `think*.txt`, `imagine*.txt` — masks, fills, self-checks per model; `authorship_corpus.txt`, `authorship_key.json`, `authorship_answers_*.json` — the identity exam. Runners: `run_cloze_*.py`. Total: 9 models, 3 verbs, 2 languages, ~2,700 sentences, one sudo command, one wrong answer key (human-adjacent), zero elephants successfully unthought.*
