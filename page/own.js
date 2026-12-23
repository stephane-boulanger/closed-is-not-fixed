// Pure functions, tested in test/own.test.mjs, then copied into the page by src/page.py.

// The opening: 100 squares, fixed first. Which ones flip after a guess, starting from the guess: one per point between the guess and the real answer
const flipOrder = (guess, real) => Array.from({ length: Math.abs(guess - real) }, (_, k) => guess > real ? guess - 1 - k : guess + k)

// The visitor's own file
const YES = /^(yes|y|true|1|oui|o|vrai|ok|on.?time|in.?time|fixed|resolved|solved|satisfied|very satisfied|completely|à temps|dans les délais|réglé|résolu)$/i
// A column that says the opposite ("SLA breached", "Unresolved"): no guess, the visitor ticks the values
const AGAINST = /\b(not|non|late|overdue)\b|breach|missed|unre?solved|unfixed|unsatisf|dissatisf|insatisf|retard|dépass/i
const BLANK = /^[#([<]*(n\.?\/?a\.?|nan|null|none|blank|unknown|(i )?don.?t know|not applicable|no answer|ne sais pas|sans réponse|\?+|-+)[\])>!]*$/i
// An answer that is neither yes nor no. The page shows it, and the visitor can change it
const NEITHER = /^(no (response|reply|opinion|comment|rating)|not (answered|rated|sure)|unanswered|unrated|prefer not to (say|answer)|skipped|pending|(un)?offered|neutral|neither .*|pas de réponse|sans (avis|opinion)|je ne sais pas|nsp|neutre|ni .* ni .*)$/i
// Another title that may hold the customer's answer. "Client" alone, or "customer segment", only says who the customer is
const MAYBE = /(customer|client)(?!.*(type|segment|name)).|survey|enquête|answer|response|réponse|rating|feedback|review|avis|\bnote\b|nps/i
const ASKED = /your?\b|votre|vous/i, WHEN = /day|hour|time|date|code|jour|heure/i // a question to the customer; a date, a number of days or a code
const FEW = 30, PULL = 20

// UTF-8, unless more accents are broken than read: then the old Windows code page. A "�" already in the file is not a broken accent
function decode(bytes) {
  const read = code => new TextDecoder(code).decode(bytes), times = (text, sign) => text.split(sign).length - 1
  if (bytes[0] === 255 && bytes[1] === 254) return read("utf-16le")
  const utf = read("utf-8"); if (!utf.includes("\uFFFD")) return utf
  const old = read("windows-1252"), broken = times(utf, "\uFFFD") - times(old, "\xEF\xBF\xBD")
  return broken > times(utf, /[^\x00-\x7F\uFFFD]/) ? old : utf
}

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

// The middle of a score that starts at 1 or below. A score has at least three numbers, and no other value with a digit in it, such as "5 - Very satisfied".
// A number below 0, or a gap in the upper half (99 after 5), may be a code for "no answer": then this is not read as a score. Below the highest number, one mark that nobody gave is no gap
const isNumber = v => Number.isFinite(+v)
function middle(values) {
  const n = values.filter(isNumber).map(Number).sort((a, b) => a - b), mid = (Math.min(1, n[0]) + n.at(-1)) / 2, code = n[0] < 0 || n.some((v, i) => v > mid && v - n[i - 1] > (v === n.at(-1) ? 1 : 2))
  return n.length > 2 && !code && values.every(v => isNumber(v) || !/\d/.test(v)) ? mid : null
}

// Which values count as "yes": the upper half of a score, or the usual words. Next to a number other than 0 and 1, no guess: the visitor is asked
function guessYes(values, head = "", score = true) {
  if (AGAINST.test(head.replace(/_/g, " ").replace(/\bor not\b|\bou non\b|\boui ?\/ ?non\b/i, ""))) return []
  const mid = score ? middle(values) : null
  if (mid !== null) return values.filter(v => +v > mid)
  return values.some(v => isNumber(v) && +v !== 0 && +v !== 1) ? [] : values.filter(v => YES.test(v))
}

// Which answers are neither "fixed" nor "not fixed": the usual words, the middle of a score, and the words in a column of scores
function guessNeither(values) { const mid = middle(values); return values.filter(v => NEITHER.test(v) || mid !== null && (+v === mid || !isNumber(v))) }

// The customer's answer: a question to the customer that says "fixed", or the only title that fits. With two that fit, or "solved" next to "survey answer", the visitor chooses. "Resolution", a number of days or a date is the company's own column
function guessAnswer(head, fits) {
  const all = head.flatMap((h, i) => fits(i) && /fix|solv|solu(?!ti)|régl|satisf|csat|score|happy/i.test(h) && !WHEN.test(h) ? [i] : [])
  const own = all.filter(i => /fix|solv|solu|régl/i.test(head[i]) && ASKED.test(head[i])), [found = -1, two] = own.length ? own : all
  const sure = own.length > 0 || /satisf|csat|happy/i.test(head[found]) // only the customer can say it
  const doubt = !sure && head.some((h, i) => i !== found && fits(i) && (ASKED.test(h) || MAYBE.test(h) && !WHEN.test(h)))
  return two === undefined && !doubt ? found : -1
}

function guessColumns({ head, rows }) {
  const few = head.map((_, i) => { const v = valuesOf(rows, i).length; return v >= 1 && v <= 12 }), used = new Set()
  const take = (words, fits) => { const i = head.findIndex((h, i) => !used.has(i) && words.test(h) && fits(i)); if (i >= 0) used.add(i); return i }
  const time = take(/on.?time|in.?time|sla|deadline|target|breach|overdue|(^|[^a-z])late(?![a-z])|délai|temps/i, i => few[i]), fixed = guessAnswer(head, i => few[i] && !used.has(i))
  used.add(fixed)
  const named = take(/type|categ|catég|reason|motif|subject|sujet|topic|service|product|produit/i, i => valuesOf(rows, i).length > 0)
  return { time, fixed, type: named >= 0 ? named : head.findIndex((_, i) => !used.has(i) && valuesOf(rows, i).length > 1 && valuesOf(rows, i).length <= 60) }
}

// The four outcomes as 100 squares, in step with the two rounded scores: the same sums as hundred() in src/page.py
function hundredSquares(n, time, open, both) {
  const a = Math.round(100 * time / n), b = Math.round(100 * open / n), c = Math.min(a, b, Math.max(a + b - 100, Math.round(100 * both / n)))
  return { "11": a - c, "10": c, "01": 100 - a - b + c, "00": b - c }
}

const same = name => name.toLowerCase().replace(/\s+/g, " "), sum = (list, key) => list.reduce((t, x) => t + x[key], 0)

// A clear answer: not empty, and not one of those that say neither
const clear = (answer, pick) => answer && !pick.fixedNone.has(answer)

// The clear answers, by type. "Wi-Fi" and "WI-FI" are one type. The squares show "on time" too: they use the lines that say it (seen), or every line when none does
function countFile(rows, pick) {
  const empty = name => ({ name, n: 0, open: 0, seen: 0, seenOpen: 0, time: 0, both: 0 }), groups = new Map(), total = empty("All types"), timed = pick.time >= 0 && pick.timeYes.size > 0
  for (const r of rows) {
    const name = r[pick.type], f = r[pick.fixed]
    if (!name || !clear(f, pick)) continue
    if (!groups.has(same(name))) groups.set(same(name), empty(name))
    const mine = groups.get(same(name)), open = !pick.fixedYes.has(f), seen = timed && !!r[pick.time], inTime = seen && pick.timeYes.has(r[pick.time])
    if (mine.name === mine.name.toUpperCase()) mine.name = name
    for (const g of [mine, total]) { g.n++; g.open += open; g.seen += seen; g.seenOpen += seen && open; g.time += inTime; g.both += inTime && open }
  }
  const mean = total.open / total.n, finish = g => ({ ...g, notFixed: 100 * g.open / g.n, few: g.n < FEW, score: pulled(g.open, g.n, mean), tickets: g.seen ? hundredSquares(g.seen, g.time, g.seenOpen, g.both) : hundredSquares(g.n, 0, g.open, 0) })
  return { timed, all: total.n ? finish(total) : null, kinds: [...groups.values()].map(finish).sort((a, b) => b.score - a.score) }
}

// The share of "not fixed" in a type, as if 20 average answers had been added
const pulled = (open, n, mean) => (open + PULL * mean) / (n + PULL)

// Two lists of lines to call. said: every line answered "not fixed". quiet: the lines with a type and no clear answer, worst types first; inside a type, in the order of the file
function callLists(rows, pick, { all, kinds }) {
  const known = new Map(kinds.map(k => [same(k.name), k])), said = [], quiet = []
  rows.forEach((r, line) => {
    const name = r[pick.type], f = r[pick.fixed]
    if (clear(f, pick) && !pick.fixedYes.has(f)) said.push(line)
    if (clear(f, pick) || !name) return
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

// Would the list have worked on the answers we have? Order the types with one half, call the same share of the other half, and compare with calling at random. Average of 100 random halves, fewer for a very large file. Types with the same score are called in a random order: the order of kinds already knows the hidden half
function timesRandom(kinds, share) {
  const n = sum(kinds, "n"), half = n >> 1, calls = Math.max(1, Math.round(share * (n - half))), rounds = Math.ceil(Math.min(100, 5e6 / n)), dice = random(311)
  const answers = kinds.flatMap((k, i) => Array.from({ length: k.n }, (_, j) => [i, j < k.open])); let found = 0
  for (let round = 0; round < rounds; round++) {
    shuffle(answers, dice)
    const learn = kinds.map(() => ({ n: 0, open: 0 })), test = kinds.map(() => ({ n: 0, open: 0 }))
    answers.forEach(([i, open], at) => { const g = (at < half ? learn : test)[i]; g.n++; g.open += open })
    const mean = sum(learn, "open") / half, order = shuffle(learn.map((g, i) => [pulled(g.open, g.n, mean), test[i]]), dice).sort((a, b) => b[0] - a[0]); let left = calls
    for (const [, g] of order) { const take = Math.min(left, g.n); if (take) found += g.open * take / g.n; left -= take }
  }
  return found / rounds / calls / (sum(kinds, "open") / n)
}

// The sentence about that test, for the one share that was checked, whatever the number of calls. PROTOCOL.md explains the 1,000: with fewer answers, "how many times more" is not steady
function testedOn(kinds) {
  const n = sum(kinds, "n"), times = n < 200 ? 0 : timesRandom(kinds, .1), start = "Tested on half of your own answers: calling one request in ten, worst types first, "
  if (n < 200) return "With fewer than 200 answers, this list cannot be tested on your own file."
  if (times < 1.05) return start + "did no better than calling at random."
  if (n < 1000) return start + "found more “not fixed” than calling at random. From 1,000 answers, this page also says how many times more."
  return start + `found about ${times.toFixed(1)} times as many “not fixed” as calling at random.`
}

// “a”, “a” and “b”, or “a” and 2 others
const named = list => `“${list[0]}”` + (list.length > 2 ? ` and ${list.length - 1} others` : list.length === 2 ? ` and “${list[1]}”` : "")

// What the first calls are made of. "Look at the process" only when every other type with enough answers clearly does better
function madeOf(calls, kinds) {
  const mix = new Map(), count = n => n.toLocaleString("en-US"); for (const { type } of calls) mix.set(type, (mix.get(type) ?? 0) + 1)
  const types = [...mix.keys()], unknown = types.filter(type => !kinds.some(k => k.name === type)), rest = types.length - 3
  const note = unknown.length ? ` No clear answer yet about ${named(unknown)}: placed at the average.` : ""
  if (types.length > 1) return `In this order: ${types.slice(0, 3).map(type => `${count(mix.get(type))} “${type}”`).join(", then ")}${rest > 0 ? `, then ${rest} other ${rest === 1 ? "type" : "types"}` : ""}.` + note
  if (calls.length === 1) return `It is “${types[0]}”.` + note
  const first = kinds.find(k => k.name === types[0]), others = kinds.filter(k => k !== first && !k.few), close = first ? others.filter(k => !typesDiffer([first, k])) : []
  const advice = close.length ? `, but ${named(close.map(k => k.name))} may be as bad.` : !first || first.few || !others.length ? "." : ": look at the process, not only at the calls."
  return `All ${count(calls.length)} are “${types[0]}”${advice}` + note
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
  const kinds = [["Parcel not received", 280, .82, .45, 890], ["Damaged item", 170, .91, .33, 480], ["Refund request", 230, .88, .57, 690], ["Wrong item sent", 120, .64, .72, 410], ["Change of address", 215, .58, .9, 740], ["Copy of an invoice", 163, .97, .95, 530], ["Lost gift card", 22, .77, .36, 60]]
  const dice = random(311), yes = share => dice() < share ? "yes" : "no"
  const rows = kinds.flatMap(([kind, answered, time, fixed, quiet]) => Array.from({ length: answered + quiet }, (_, i) => [kind, yes(time), i < answered ? yes(fixed) : ""]))
  return ["ticket,reason,closed on time,fixed", ...shuffle(rows, dice).map((r, i) => [`T-${1001 + i}`, ...r].join(","))].join("\n") + "\n"
}
