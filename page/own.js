// Pure functions, tested in test/own.test.mjs, then copied into the page by src/page.py.

// The opening: 100 squares, fixed first. Which ones flip after a guess, starting from the guess: one per point between the guess and the real answer
const flipOrder = (guess, real) => Array.from({ length: Math.abs(guess - real) }, (_, k) => guess > real ? guess - 1 - k : guess + k)

// The visitor's own file
const YES = /^(yes|y|true|1|oui|o|vrai|ok|on.?time|in.?time|fixed|resolved|solved|satisfied|very satisfied|à temps|dans les délais|réglé|résolu)$/i
// A column that says the opposite ("SLA breached", "Unresolved"): no guess, the visitor ticks the values
const AGAINST = /\b(not|non|late|overdue)\b|breach|missed|unre?solved|unfixed|unsatisf|dissatisf|insatisf|retard|dépass/i
const BLANK = /^(n\/?a|null|none|unknown|don.?t know|not applicable|no answer|ne sais pas|sans réponse|\?|-)$/i
const FEW = 30, PULL = 20

// Comma, semicolon or tab, quoted fields, line breaks inside quotes, any line ending
function readCsv(text) {
  text = text.replace(/^\uFEFF?(sep=.(\r\n|\r|\n))?/i, "")
  const head = text.split(/\r?\n|\r/, 1)[0], cut = [",", ";", "\t"].sort((a, b) => head.split(b).length - head.split(a).length)[0]
  const rows = []; let row = [], cell = "", quoted = false
  const endCell = () => { const v = cell.trim(); row.push(BLANK.test(v) ? "" : v); cell = "" }, endRow = () => { endCell(); if (row.some(Boolean)) rows.push(row); row = [] }
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) { if (c !== '"') cell += c; else if (text[i + 1] === '"') { cell += c; i++ } else quoted = false }
    else if (c === '"' && !cell.trim()) { quoted = true; cell = "" }
    else if (c === cut) endCell()
    else if (c === "\n" || c === "\r") { if (c === "\r" && text[i + 1] === "\n") i++; endRow() }
    else cell += c
  }
  endRow()
  return { head: rows[0] ?? [], rows: rows.slice(1) }
}

const valuesOf = (rows, col) => [...new Set(rows.map(r => r[col]).filter(Boolean))]

// Which values count as "yes": the usual words, or the upper half of a score that starts at 1 or below
function guessYes(values, head = "", score = true) {
  if (AGAINST.test(head.replace(/_/g, " ").replace(/\bor not\b|\bou non\b|\boui ?\/ ?non\b/i, ""))) return []
  const n = values.map(Number)
  if (score && values.length > 2 && n.every(Number.isFinite)) { const mid = (Math.min(1, ...n) + Math.max(...n)) / 2; return values.filter((_, i) => n[i] > mid) }
  return values.filter(v => YES.test(v))
}

function guessColumns({ head, rows }) {
  const few = head.map((_, i) => { const v = valuesOf(rows, i).length; return v >= 1 && v <= 12 }), used = new Set()
  const take = (words, fits) => { const i = head.findIndex((h, i) => !used.has(i) && words.test(h) && fits(i)); if (i >= 0) used.add(i); return i }
  const time = take(/on.?time|in.?time|sla|deadline|délai|temps/i, i => few[i]), fixed = take(/fix|sol[uv]|réso|régl|satisf|score|happy/i, i => few[i])
  const named = take(/type|categ|catég|reason|motif|subject|sujet|topic|service|product|produit/i, i => valuesOf(rows, i).length > 0)
  return { time, fixed, type: named >= 0 ? named : head.findIndex((_, i) => !used.has(i) && valuesOf(rows, i).length > 1 && valuesOf(rows, i).length <= 60) }
}

// The four outcomes as 100 squares, in step with the two rounded scores: the same sums as hundred() in src/page.py
function hundredSquares(n, time, open, both) {
  const a = Math.round(100 * time / n), b = Math.round(100 * open / n), c = Math.min(a, b, Math.max(a + b - 100, Math.round(100 * both / n)))
  return { "11": a - c, "10": c, "01": 100 - a - b + c, "00": b - c }
}

function countFile(rows, pick) {
  const groups = new Map(), total = { name: "All rows", n: 0, time: 0, open: 0, both: 0 }; let skipped = 0
  for (const r of rows) {
    const name = r[pick.type], t = r[pick.time], f = r[pick.fixed]
    if (!name || !t || !f) { skipped++; continue }
    if (!groups.has(name)) groups.set(name, { name, n: 0, time: 0, open: 0, both: 0 })
    const inTime = pick.timeYes.has(t), open = !pick.fixedYes.has(f)
    for (const g of [groups.get(name), total]) { g.n++; g.time += inTime; g.open += open; g.both += inTime && open }
  }
  const mean = total.open / total.n, finish = g => ({ ...g, onTime: 100 * g.time / g.n, notFixed: 100 * g.open / g.n, few: g.n < FEW, score: (g.open + PULL * mean) / (g.n + PULL), tickets: hundredSquares(g.n, g.time, g.open, g.both) })
  return { skipped, all: total.n ? finish(total) : null, kinds: [...groups.values()].map(finish).sort((a, b) => b.score - a.score) }
}

// 900 fictional answers from a fictional parcel company, always the same
function sampleCsv() {
  const kinds = [["Parcel not received", 210, .82, .41], ["Damaged item", 130, .91, .38], ["Refund request", 170, .88, .57], ["Wrong item sent", 90, .64, .72], ["Change of address", 160, .58, .9], ["Copy of an invoice", 118, .97, .95], ["Lost gift card", 22, .77, .36]]
  let s = 311; const dice = () => (s = s * 16807 % 2147483647) / 2147483647
  return ["reason,closed on time,fixed", ...kinds.flatMap(([k, n, time, fixed]) => Array.from({ length: n }, () => [k, dice() < time ? "yes" : "no", dice() < fixed ? "yes" : "no"].join(",")))].join("\n") + "\n"
}
