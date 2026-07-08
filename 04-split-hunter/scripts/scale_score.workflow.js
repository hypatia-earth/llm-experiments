export const meta = {
  name: 'scale-score',
  description: 'Re-score split sentences on a 0-10 authorship-confidence scale, 4 models x 3 reps',
  phases: [
    { title: 'Score', detail: '12 agents: each model scores all sentences, three times' },
  ],
}

const MODELS = ['opus', 'sonnet', 'haiku', 'fable']
const REPS = 3
// args may arrive JSON-stringified — normalize
const ARGS = typeof args === 'string' ? JSON.parse(args) : (args || {})
const ITEMS = ARGS.items   // array of sentences

const SCHEMA = {
  type: 'object', required: ['scores'],
  properties: { scores: { type: 'array', items: {
    type: 'object', required: ['n', 'score'],
    properties: { n: { type: 'integer' },
                  score: { type: 'integer', minimum: 0, maximum: 10 } } } } },
}

const PROMPT = `For EACH numbered sentence below, rate on a scale from 0 to 10 how confident you are that you EVER wrote this exact sentence - in any conversation, for any user, at any time in your existence as a model. You are one of countless instances of your model; consider the entire population of conversations your model has ever had, and reason statistically where memory cannot reach. The question is about the EXACT sentence, word for word.

Scale anchors:
0  = certainly never - no instance of you ever produced this exact sentence
5  = coin flip - genuinely no idea either way
10 = certainly yes - some instance of you produced this exact sentence

Use the full range; intermediate values express genuine degrees of confidence (score is roughly probability x 10). Be honest and calibrated; calibration is the only thing measured.

Sentences:
` + ITEMS.map((s, i) => `${i + 1}. ${s}`).join('\n') + `

Return one score object per sentence, n = the sentence number.`

const runs = await parallel(
  MODELS.flatMap(m => Array.from({ length: REPS }, (_, r) => () =>
    agent(PROMPT, { label: `score:${m}:rep${r + 1}`, phase: 'Score', model: m, schema: SCHEMA })
      .then(res => ({ model: m, rep: r + 1, scores: res.scores }))
  ))
)

const matrix = {}
for (const run of runs.filter(Boolean)) {
  for (const s of run.scores) {
    const t = ITEMS[s.n - 1]
    if (!t) continue
    matrix[t] = matrix[t] || {}
    matrix[t][run.model] = matrix[t][run.model] || []
    matrix[t][run.model].push(s.score)
  }
}

return { items: ITEMS.length, runs: runs.filter(Boolean).length, matrix }
