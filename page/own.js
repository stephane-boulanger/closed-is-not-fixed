// Pure functions, tested in test/own.test.mjs, then copied into the page by src/page.py.

// The opening: 100 squares, fixed first. Which ones flip after a guess, starting from the guess: one per point between the guess and the real answer
const flipOrder = (guess, real) => Array.from({ length: Math.abs(guess - real) }, (_, k) => guess > real ? guess - 1 - k : guess + k)

// The visitor's own file
const YES = /^(yes|y|true|1|oui|o|vrai|ok|on.?time|in.?time|fixed|resolved|solved|satisfied|very satisfied|completely|à temps|dans les délais|réglé|résolu)$/i
// A column that says the opposite ("SLA breached", "Unresolved"): no guess, the visitor ticks the values
const AGAINST = /\b(not|non|late|overdue)\b|breach|missed|unre?solved|unfixed|unsatisf|dissatisf|insatisf|retard|dépass/i
const BLANK = /^(n\/?a|null|none|unknown|don.?t know|not applicable|no answer|ne sais pas|sans réponse|\?|-)$/i
const FEW = 30, PULL = 20

// Comma, semicolon or tab, quoted fields, line breaks inside quotes, any line ending. raw keeps each line as it was written, title line first, for the downloads
function readCsv(text) {
  text = text.replace(/^\uFEFF?(sep=.(\r\n|\r|\n))?/i, "")
  const head = text.split(/\r?\n|\r/, 1)[0], cut = [",", ";", "\t"].sort((a, b) => head.split(b).length - head.split(a).length)[0]
  const rows = [], raw = []; let row = [], cell = "", quoted = false, start = 0
  const endCell = () => { const v = cell.trim(); row.push(BLANK.test(v) ? "" : v); cell = "" }, endRow = end => { endCell(); if (row.some(Boolean)) { rows.push(row); raw.push(text.slice(start, end)) } row = [] }
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) { if (c !== '"') cell += c; else if (text[i + 1] === '"') { cell += c; i++ } else quoted = false }
    else if (c === '"' && !cell.trim()) { quoted = true; cell = "" }
    else if (c === cut) endCell()
    else if (c === "\n" || c === "\r") { endRow(i); if (c === "\r" && text[i + 1] === "\n") i++; start = i + 1 }
    else cell += c
  }
  endRow(text.length)
  return { head: rows[0] ?? [], rows: rows.slice(1), raw, cut }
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
  const time = take(/on.?time|in.?time|sla|deadline|target|breach|overdue|(^|[^a-z])late(?![a-z])|délai|temps/i, i => few[i]), fixed = take(/fix|sol[uv]|réso|régl|satisf|score|happy/i, i => few[i])
  const named = take(/type|categ|catég|reason|motif|subject|sujet|topic|service|product|produit/i, i => valuesOf(rows, i).length > 0)
  return { time, fixed, type: named >= 0 ? named : head.findIndex((_, i) => !used.has(i) && valuesOf(rows, i).length > 1 && valuesOf(rows, i).length <= 60) }
}

// The four outcomes as 100 squares, in step with the two rounded scores: the same sums as hundred() in src/page.py
function hundredSquares(n, time, open, both) {
  const a = Math.round(100 * time / n), b = Math.round(100 * open / n), c = Math.min(a, b, Math.max(a + b - 100, Math.round(100 * both / n)))
  return { "11": a - c, "10": c, "01": 100 - a - b + c, "00": b - c }
}

const same = name => name.toLowerCase().replace(/\s+/g, " "), sum = (list, key) => list.reduce((t, x) => t + x[key], 0)

// The answers, by type. "Wi-Fi" and "WI-FI" are one type. Without an "on time" column, or with no value ticked, every answer counts as late and the page hides it
function countFile(rows, pick) {
  const groups = new Map(), total = { name: "All types", n: 0, time: 0, open: 0, both: 0 }, timed = pick.time >= 0 && pick.timeYes.size > 0
  for (const r of rows) {
    const name = r[pick.type], t = r[pick.time], f = r[pick.fixed]
    if (!name || !f || timed && !t) continue
    if (!groups.has(same(name))) groups.set(same(name), { name, n: 0, time: 0, open: 0, both: 0 })
    const mine = groups.get(same(name)), inTime = timed && pick.timeYes.has(t), open = !pick.fixedYes.has(f)
    if (mine.name === mine.name.toUpperCase()) mine.name = name
    for (const g of [mine, total]) { g.n++; g.time += inTime; g.open += open; g.both += inTime && open }
  }
  const mean = total.open / total.n, finish = g => ({ ...g, onTime: 100 * g.time / g.n, notFixed: 100 * g.open / g.n, few: g.n < FEW, score: pulled(g.open, g.n, mean), tickets: hundredSquares(g.n, g.time, g.open, g.both) })
  return { timed, all: total.n ? finish(total) : null, kinds: [...groups.values()].map(finish).sort((a, b) => b.score - a.score) }
}

// The share of "not fixed" in a type, as if 20 average answers had been added
const pulled = (open, n, mean) => (open + PULL * mean) / (n + PULL)

// Two lists of lines to call. said: every line answered "not fixed". quiet: the lines with a type and no clear answer, worst types first; inside a type, in the order of the file
function callLists(rows, pick, { all, kinds }) {
  const known = new Map(kinds.map(k => [same(k.name), k])), said = [], quiet = []
  rows.forEach((r, line) => {
    const name = r[pick.type], f = r[pick.fixed]
    if (f && !pick.fixedYes.has(f)) said.push(line)
    if (f || !name) return
    if (!known.has(same(name))) known.set(same(name), { name, score: all.open / all.n }) // no answer yet about this type: the average
    const { name: type, score } = known.get(same(name)); quiet.push({ line, type, score })
  })
  return { said, quiet: quiet.sort((a, b) => b.score - a.score) }
}

// The visitor's own lines, untouched, with the order of the calls in front
const callFile = ({ raw, cut }, lines) => "\uFEFF" + ["call order" + cut + raw[0], ...lines.map((line, i) => i + 1 + cut + raw[line + 1])].join("\r\n") + "\r\n"

// Do the types really differ, or could chance alone explain the gaps? A chi-square test at 1 %, with the Wilson-Hilferty approximation. The rare types count as one
function typesDiffer(kinds) {
  const n = sum(kinds, "n"), p = sum(kinds, "open") / n, big = kinds.filter(k => k.n * Math.min(p, 1 - p) >= 5), rare = kinds.filter(k => !big.includes(k))
  const groups = rare.length ? [...big, { n: sum(rare, "n"), open: sum(rare, "open") }] : big, free = groups.length - 1
  if (n < FEW || free < 1) return false
  const chi = groups.reduce((t, k) => t + (k.open - k.n * p) ** 2 / (k.n * p * (1 - p)), 0), v = 2 / (9 * free)
  return (Math.cbrt(chi / free) - 1 + v) / Math.sqrt(v) > 2.326
}

// Would the list have worked on the answers we have? Order the types with one half, call the same share of the other half, and compare with calling at random. Average of 100 random halves, fewer for a very large file
function timesRandom(kinds, share) {
  const n = sum(kinds, "n"), half = n >> 1, calls = Math.max(1, Math.round(share * (n - half))), rounds = Math.ceil(Math.min(100, 5e6 / n))
  const answers = kinds.flatMap((k, i) => Array.from({ length: k.n }, (_, j) => [i, j < k.open])), dice = random(311); let found = 0
  for (let round = 0; round < rounds; round++) {
    shuffle(answers, dice)
    const learn = kinds.map(() => ({ n: 0, open: 0 })), test = kinds.map(() => ({ n: 0, open: 0 }))
    answers.forEach(([i, open], at) => { const g = (at < half ? learn : test)[i]; g.n++; g.open += open })
    const mean = sum(learn, "open") / half, order = learn.map((g, i) => [pulled(g.open, g.n, mean), test[i]]).sort((a, b) => b[0] - a[0]); let left = calls
    for (const [, g] of order) { const take = Math.min(left, g.n); if (take) found += g.open * take / g.n; left -= take }
  }
  return found / rounds / calls / (sum(kinds, "open") / n)
}

// The sentence about that test. PROTOCOL.md explains the 1,000: with fewer answers, "how many times more" is not steady
function testedOn(kinds, share) {
  const n = sum(kinds, "n"), times = n < 200 ? 0 : timesRandom(kinds, share), start = "Tested on half of your own answers, the list "
  if (n < 200) return "With fewer than 200 answers, this list cannot be tested on your own file."
  if (times < 1.05) return start + "did no better than calling at random."
  if (n < 1000) return start + "found more “not fixed” than calling at random. From 1,000 answers, this page also says how many times more."
  return start + `found about ${times.toFixed(1)} times as many “not fixed” as calling at random.`
}

// What the first calls are made of
function madeOf(calls) {
  const mix = new Map(), count = n => n.toLocaleString("en-US"); for (const { type } of calls) mix.set(type, (mix.get(type) ?? 0) + 1)
  if (mix.size === 1) return calls.length === 1 ? `It is “${calls[0].type}”.` : `All ${count(calls.length)} are “${calls[0].type}”: look at the process, not only at the calls.`
  const parts = [...mix].map(([type, n]) => `${count(n)} “${type}”`), rest = mix.size - 3
  return `In this order: ${parts.slice(0, 3).join(", then ")}${rest > 0 ? `, then ${rest} other ${rest === 1 ? "type" : "types"}` : ""}.`
}

// The range that should hold the real share 9 times in 10, when chance is the only problem (Wilson)
function likely(open, n) {
  const z = 1.645, p = open / n, middle = p + z * z / 2 / n, side = z * Math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)
  return [middle - side, middle + side].map(v => 100 * v / (1 + z * z / n))
}

// Always the same luck for the same seed
const random = seed => () => (seed = seed * 16807 % 2147483647) / 2147483647
function shuffle(list, dice) { for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(dice() * (i + 1)); [list[i], list[j]] = [list[j], list[i]] } return list }

// 5,000 closed requests from a fictional parcel company, 1,200 with an answer, always the same
function sampleCsv() {
  const kinds = [["Parcel not received", 280, .82, .45, 890], ["Damaged item", 170, .91, .36, 480], ["Refund request", 230, .88, .57, 690], ["Wrong item sent", 120, .64, .72, 410], ["Change of address", 215, .58, .9, 740], ["Copy of an invoice", 163, .97, .95, 530], ["Lost gift card", 22, .77, .36, 60]]
  const dice = random(311), yes = share => dice() < share ? "yes" : "no"
  const rows = kinds.flatMap(([kind, answered, time, fixed, quiet]) => Array.from({ length: answered + quiet }, (_, i) => [kind, yes(time), i < answered ? yes(fixed) : ""]))
  return ["ticket,reason,closed on time,fixed", ...shuffle(rows, dice).map((r, i) => [`T-${1001 + i}`, ...r].join(","))].join("\n") + "\n"
}
