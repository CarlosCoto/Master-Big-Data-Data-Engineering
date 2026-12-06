// Reference only: a hand-written example of what Claude can generate for the prompt in the README.
// Claude Code does not load it from here. Your saved version goes to .claude/workflows/ and may look different.
export const meta = {
  name: 'review-file',
  description: 'Review one Python file with two parallel reviewers and write the merged findings to REVIEW.md',
}

// The file to review comes in through args. Default: orders.py
const file = typeof args === 'string' ? args : (args?.file ?? 'orders.py')

const findingsSchema = {
  type: 'object',
  required: ['findings'],
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        required: ['line', 'problem', 'fix'],
        properties: {
          line: { type: 'integer' },
          problem: { type: 'string' },
          fix: { type: 'string' },
        },
      },
    },
  },
}

const reviewers = [
  {
    name: 'bugs',
    focus: 'bugs only: wrong results, crashes, edge cases (empty input, zero, None) and misused language features. Ignore style',
  },
  {
    name: 'style',
    focus: 'readability and style only: PEP 8, unclear names, missing docstrings, magic numbers and dead code. Ignore bugs',
  },
]

// Phase 1: both reviewers run at the same time. Each one returns JSON, not prose
phase('Review')
const reviews = await pipeline(reviewers, r =>
  agent(
    `Read ${file} and review it for ${r.focus}. Do not edit any file. ` +
      'Return one finding per problem, with the line number, the problem and a suggested fix.',
    { label: r.name, schema: findingsSchema },
  ),
)

const results = reviewers.map((r, i) => ({
  reviewer: r.name,
  findings: reviews[i]?.findings ?? [],
}))
log(`Found ${results[0].findings.length} bugs and ${results[1].findings.length} style issues`)

// Phase 2: the script passes the results to one agent, which writes the report
phase('Report')
await agent(
  `Write REVIEW.md with the review of ${file}. Use a "## Bugs" section and a "## Style" section, ` +
    'each with a table: | # | Line | Problem | Suggested fix |. Sort each table by line and remove duplicates. ' +
    `Do not change ${file}. Findings (JSON):\n${JSON.stringify(results, null, 2)}`,
  { label: 'report' },
)

return `REVIEW.md written: ${results[0].findings.length} bugs, ${results[1].findings.length} style issues in ${file}`
