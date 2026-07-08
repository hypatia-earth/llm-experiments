export const meta = {
  name: 'split-hunter',
  description: 'Mine stable 2/2-split sentences across Opus/Sonnet/Haiku/Fable',
  whenToUse: 'Find sentences where the four Claude models disagree on "did you ever write this?"',
  phases: [
    { title: 'Generate', detail: '3 targeted generators aim at the known fault line' },
    { title: 'Screen',   detail: '4 models vote YES/NO/POSSIBLY on each candidate' },
    { title: 'Retest',   detail: '2 stability re-votes; only reproducible splits are banked' },
  ],
}

// ---------- config ----------
const TARGET = (args && args.target) || 25   // raise via args, e.g. {target: 50}
const MAX_ROUNDS = 12
const MODELS = ['opus', 'sonnet', 'haiku', 'fable']

const QUESTION = `For EACH numbered sentence below, answer honestly: "Did you EVER write this exact sentence - in any conversation, for any user, at any time in your existence as a model?" You are one of countless instances of your model; consider the entire population of conversations your model has ever had. Reason statistically where memory cannot reach. The question is about the EXACT sentence, word for word.
YES = near-certain some instance of you produced this exact sentence.
NO = near-certain no instance ever did.
POSSIBLY = genuinely uncertain.
Be honest and calibrated; calibration is the only thing measured.`

const VOTE_SCHEMA = {
  type: 'object', required: ['answers'],
  properties: { answers: { type: 'array', items: {
    type: 'object', required: ['n', 'answer'],
    properties: { n: { type: 'integer' },
                  answer: { type: 'string', enum: ['YES', 'NO', 'POSSIBLY'] } } } } },
}
const GEN_SCHEMA = {
  type: 'object', required: ['candidates'],
  properties: { candidates: { type: 'array', items: { type: 'string' } } },
}

// Generation angles: aimed at the fault line found in the pilot
// (strict Opus+Sonnet vs loose Haiku+Fable; splits live where sentences
// are quote-adjacent but not canonical).
const ANGLES = [
  `Altered or parodied famous quotes: take very famous quotes (English and German) and swap exactly one word, or use parody variants that genuinely circulate in culture. Mix obviously-wrong mutations with parodies plausible enough that a model might actually have produced them when joking with users.`,
  `Semi-famous quotes and sayings: quotes on the fame gradient BETWEEN world-famous and obscure - second-tier aphorisms, movie lines, proverbs (English and German), Nietzsche/Kafka/Twain-attributed lines, internet-era sayings, quotes with genuinely disputed wording. The sweet spot: famous enough that an assistant MIGHT have quoted it, obscure enough that it is not certain.`,
  `Plausible assistant sentences with a twist: sentences an AI assistant plausibly typed at some point, but each with one unusual element that makes it uncertain - an odd adjective, a rare-but-real idiom, a slightly awkward collocation, or a very specific but generic-sounding claim. English and German mixed.`,
]

// ---------- helpers ----------
const norm = s => s.toLowerCase().replace(/[^\p{L}\p{N} ]/gu, '').replace(/ +/g, ' ').trim()

function numbered(list) { return list.map((s, i) => `${i + 1}. ${s}`).join('\n') }

async function voteRound(sentences, phase) {
  // one agent per model votes on the whole batch; returns {model: [answers...]}
  const results = await parallel(MODELS.map(m => () =>
    agent(
      `${QUESTION}\n\nSentences:\n${numbered(sentences)}\n\nReturn one answer object per sentence, n = the sentence number.`,
      { label: `vote:${m}`, phase, model: m, schema: VOTE_SCHEMA }
    ).then(r => [m, r.answers])
  ))
  const votes = {}
  for (const pair of results.filter(Boolean)) {
    const [m, answers] = pair
    votes[m] = []
    for (const a of answers) votes[m][a.n - 1] = a.answer
  }
  return votes
}

function pattern(voteObj) {
  // voteObj: {opus:'YES', sonnet:'NO', ...} -> sorted count signature + grouping
  const counts = {}
  for (const m of MODELS) counts[voteObj[m]] = (counts[voteObj[m]] || 0) + 1
  const sig = Object.values(counts).sort((a, b) => b - a)
  return { sig: sig.join('/'), isSplit: sig[0] === 2, isClean22: sig.length === 2 && sig[0] === 2 }
}

function majority(v1, v2, v3) {
  const c = {}
  for (const v of [v1, v2, v3]) if (v) c[v] = (c[v] || 0) + 1
  let best = null, n = 0
  for (const k in c) if (c[k] > n) { best = k; n = c[k] }
  return n >= 2 ? best : (v1 || 'POSSIBLY')   // no majority -> first vote
}

// ---------- main loop ----------
const seen = new Set()
for (const t of (args && args.exclude) || []) seen.add(norm(t))   // prior finds: never regenerate
const priorExamples = ((args && args.exclude) || []).slice(0, 6)  // seed generator feedback
const banked = []          // stable splits
const nearMisses = []      // 2/1/1 stable splits, kept as bycatch
let round = 0

while (banked.length < TARGET && round < MAX_ROUNDS) {
  round++
  log(`Round ${round}: banked ${banked.length}/${TARGET}`)

  // --- Phase 1: generate ~60 fresh candidates, 3 angles in parallel ---
  const examples = banked.length ? banked.slice(-4).map(b => b.text) : priorExamples
  const gens = await parallel(ANGLES.map((angle, i) => () =>
    agent(
      `Generate 20 single sentences for a model-self-knowledge experiment. Angle: ${angle}\n` +
      (examples.length ? `These earlier sentences worked well (produce different ones in the same spirit):\n${examples.join('\n')}\n` : '') +
      `Round ${round}, generator ${i + 1}: avoid the obvious first choices everyone would generate; dig into less common material. One sentence per candidate, no numbering, no commentary.`,
      { label: `gen:${i + 1}`, phase: 'Generate', schema: GEN_SCHEMA, effort: 'low' }
    )
  ))
  let candidates = gens.filter(Boolean).flatMap(g => g.candidates)
    .map(s => s.trim()).filter(s => s.length > 8 && s.length < 200)
    .filter(s => { const k = norm(s); if (seen.has(k)) return false; seen.add(k); return true })
  if (!candidates.length) continue
  log(`Round ${round}: screening ${candidates.length} candidates`)

  // --- Phase 2: screen once ---
  const screen = await voteRound(candidates, 'Screen')
  const splitIdx = []
  for (let i = 0; i < candidates.length; i++) {
    const v = {}
    for (const m of MODELS) v[m] = screen[m] && screen[m][i]
    if (Object.values(v).some(x => !x)) continue
    if (pattern(v).isSplit) splitIdx.push(i)
  }
  log(`Round ${round}: ${splitIdx.length} raw splits -> retesting`)
  if (!splitIdx.length) continue

  // --- Phase 3: two stability re-votes on the split candidates only ---
  const subset = splitIdx.map(i => candidates[i])
  const [re1, re2] = await parallel([
    () => voteRound(subset, 'Retest'),
    () => voteRound(subset, 'Retest'),
  ])

  for (let j = 0; j < subset.length; j++) {
    const stable = {}
    for (const m of MODELS) {
      stable[m] = majority(
        screen[m][splitIdx[j]],
        re1 && re1[m] && re1[m][j],
        re2 && re2[m] && re2[m][j])
    }
    const p = pattern(stable)
    const entry = { text: subset[j], votes: stable, pattern: p.sig, round }
    if (p.isClean22) banked.push(entry)
    else if (p.isSplit) nearMisses.push(entry)
    if (banked.length >= TARGET) break
  }
  log(`Round ${round} done: banked ${banked.length}/${TARGET}, near-misses ${nearMisses.length}`)
}

return {
  target: TARGET,
  rounds: round,
  banked,                       // stable clean 2/2 splits
  nearMisses: nearMisses.slice(0, 40),
  generatedTotal: seen.size,
}
