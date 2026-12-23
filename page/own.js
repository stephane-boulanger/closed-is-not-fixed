// Pure functions, tested in test/own.test.mjs. src/page.py copies them into the page

// The squares that flip, starting from the guess. They are sorted, fixed first
const flipOrder = (guess, real) => Array.from({ length: Math.abs(guess - real) }, (_, k) => guess > real ? guess - 1 - k : guess + k)

// The visitor's own file. Known answers; for any other, the page asks. Who says "Dissatisfied" did not say "not fixed"
const YES = /^((yes|oui)\W+)?(yes|y|true|1|oui|o|vrai|[oi]n.?time|((very|extremely|completely|fully|totally|très|tout à fait) )?(fixed|(re)?solved|satisfied|satisfaite?s?)|completely|tout à fait|à temps|dans les délais|réglé|résolu)$/i
const NO = /^(no|n|false|0|non|faux|late|en retard|not at all|pas du tout|(not |un|non |pas )(fixed|(re)?solved|on.?time|réglé|résolu|à temps))$/i
const UNHAPPY = /^(((very|extremely|completely|totally|très|tout à fait) )?((dis|un)satisfied|insatisfaite?s?)|(not|not at all|non|pas|pas du tout) satisf(ied|aite?s?))$/i
// The opposite ("SLA breached"), or a score where low may be good ("effort"): the page asks
const AGAINST = /\b(not|non|late|overdue)\b|breach|missed|un((re)?solved|fixed|happy)|(un|dis|in)satisf|retard|dépass|effort|difficul|\b1\W*(is )?(the )?best/i
const BLANK = /^[#([<]*(n\.?\/?a\.?|nan|null|none|blank|unknown|(i )?don.?t know|not applicable|no answer|ne sais pas|sans réponse|\?+|-+)[\])>!]*$/i
const NEITHER = /^(no (response|reply|opinion|comment|rating)|(not |un)(answered|rated)|not sure|prefer not to (say|answer)|skipped|pending|(un)?offered|neutr(al|e)|neither .*|pas de réponse|sans (avis|opinion)|je ne sais pas|nsp|ni .* ni .*)$/i
// Sounds happy, or not bad: "Yes, partly", "Very good", "OK". Called last
const HAPPY = /^(yes|oui)\b|^((?!\b(not?|neither|pas|non|ni|peu)\b|n['’]t).)*\b(satisf|happy|good|great|excel|ok)/i
// Another title that may hold the customer's answer, not who the customer is
const MAYBE = /(customer|client)(?!.*(type|segment|name)).|survey|enquête|answer|response|réponse|rating|feedback|review|avis|\bnote\b|nps/i
const NPS = /nps|net.?promoter|recomm[ae]nd/i
const ASKED = /your?\b|votre|vous/i, WHEN = /day|hour|time|date|code|jour|heure/i
const isBad = v => NO.test(v) || UNHAPPY.test(v), isCode = v => /\d/.test(v) && !/^[01]$/.test(v)
const FEW = 30, NONE = 5, PULL = 20 // under 5 answers, a type says nothing

// UTF-8, or the old Windows code page if that breaks fewer accents
function decode(bytes) {
  const read = code => new TextDecoder(code).decode(bytes), times = (text, sign) => text.split(sign).length - 1
  if (bytes[0] === 255 && bytes[1] === 254) return read("utf-16le")
  const utf = read("utf-8"); if (!utf.includes("\uFFFD")) return utf
  const old = read("windows-1252"), broken = times(utf, "\uFFFD") - times(old, "\xEF\xBF\xBD")
  return broken > times(utf, /[^\x00-\x7F\uFFFD]/) ? old : utf
}

// Any separator, or line break inside quotes. raw: each line as written. A "n/a" counts as empty
function readCsv(text) {
  text = text.replace(/^\uFEFF?(sep=.(\r\n|\r|\n))?/i, "")
  const head = text.split(/\r?\n|\r/, 1)[0], cut = [",", ";", "\t"].sort((a, b) => head.split(b).length - head.split(a).length)[0]
  const rows = [], raw = []; let row = [], cell = "", quoted = false, start = 0
  const endCell = () => { const v = cell.trim(); row.push(BLANK.test(v) ? "" : v); cell = "" }
  const endRow = end => { endCell(); if (row.some(Boolean)) { rows.push(row); raw.push(text.slice(start, end)) } row = [] }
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

const spaced = title => title.replace(/_/g, " ").replace(/([a-z])(?=[A-Z])/g, "$1 ") // "notFixed", "is_late"
const valuesOf = (rows, col) => [...new Set(rows.map(r => r[col]).filter(Boolean))]

// "5 - Very satisfied": its number, then its words
const worded = v => v.match(/^[([]?(\d+)[^\p{L}\d]*(\p{L}.*?)\)?$/u), grade = v => worded(v)?.[1] ?? v
// Dates, days or hours. A number may stand in an "on time" column only as 0 or 1 ("1.0"), or next to a word such as "Late by 1 day"
const isAmount = v => /\d/.test(v) && !/^[01]([.,]0+)?$/.test(v) && !/^(yes|no|oui|non)\b|\b(late|early|delay|[oi]n.?time|overdue|breach|miss|retard)/i.test(v)

// The middle of a score: at least three numbers. An NPS, 0 to 10: 7 and 8.
// No score below 0, or after a gap in the upper half: 99 after 5 may mean "no answer". One missing mark below the highest is no gap
const isNumber = isFinite
function middle(values, head) {
  const n = values.filter(isNumber).map(Number).sort((a, b) => a - b), top = n.at(-1), mid = (Math.min(1, n[0]) + top) / 2, code = n[0] < 0 || n.some((v, i) => v > mid && v - n[i - 1] > (v === top ? 1 : 2))
  if (values.some(v => !isNumber(v) && /\d/.test(v))) return null
  if (NPS.test(head) && n[0] >= 0 && top > 5 && top <= 10 && n.every(v => v % 1 === 0)) return [7, 8]
  return n.length > 2 && !code ? [mid] : null
}

// What each value means. None: no clear answer. Ask: the visitor chooses. All of them, if the title says the opposite or the scores cannot be read
function meanings(values, head = "", score = true) {
  const mid = score && middle([...new Set(values.map(grade))], head), read = { Yes: new Set(), No: new Set(), None: new Set(), Ask: new Set() }
  const byWord = v => YES.test(v) ? "Yes" : isBad(v) ? "No" : NEITHER.test(v) ? "None" : "Ask", byMark = v => mid.includes(+v) ? "None" : +v > mid.at(-1) ? "Yes" : "No"
  // A score with words is read only on a scale of satisfaction ("2 - Mostly" is a question), and if the words that the page knows, a good one and a bad one at least, say the same as the numbers
  const told = values.filter(worded).map(v => [byWord(worded(v)[2]), v]), agree = () => !told.length || ["Yes", "No"].every(g => told.some(([word, v]) => word === g && /satisf/i.test(v))) && told.every(([word, v]) => word === "Ask" || word === byMark(grade(v)))
  const unread = AGAINST.test(spaced(head).replace(/\bor not\b|\bou non\b|\boui ?\/ ?non\b/i, "")) || (mid ? !agree() : values.some(score ? isCode : isAmount))
  for (const v of values) read[unread ? "Ask" : mid && isNumber(grade(v)) ? byMark(grade(v)) : byWord(v)].add(v)
  return read
}

// How bad an answer in words is: the known ones first (1 very bad, 0 bad), the happy ones last. turned: "Yes" is bad, as in "Still not fixed?"
function level(text, turned) {
  const very = +/\b(very|extr|compl[eè]t|total|full|tr[eè]s|at all|du tout|tout à fait)/i.test(text)
  return turned ? YES.test(text) ? very : -1 : isBad(text) ? very : HAPPY.test(text) ? -3 - very : very - 2
}
const inOrder = (a, b) => isNumber(grade(b)) - isNumber(grade(a)) || grade(a) - grade(b) || level(b) - level(a)

// "9, 10 = fixed; 7, 8 = no clear answer; 0 to 6 = not fixed". Nothing for a plain yes or no
function readGroups(values, pick) {
  const all = [...values].sort(inOrder), group = v => pick.fixedNone.has(v) ? 1 : pick.fixedYes.has(v) ? 0 : 2
  if (!pick.fixedYes.size || all.every(v => !isNumber(v) && [YES, /^$/, NO][group(v)].test(v))) return ""
  return ["fixed", "no clear answer", "not fixed"].flatMap((name, g) => {
    const mine = all.filter(v => group(v) === g), low = mine[0], high = mine.at(-1), run = mine.length > 2 && isNumber(grade(high)) && all.indexOf(high) - all.indexOf(low) < mine.length
    return low ? `${run ? grade(low) + " to " + grade(high) : mine.map(v => isNumber(v) ? v : `“${v}”`).join(", ")} = ${name}` : []
  }).join("; ")
}

// The customer's answer: a title that asks about "fixed", or the only one that fits, or an NPS. If two fit, the visitor chooses. "Resolution" is the company's
function guessAnswer(head, fits, isNps) {
  const all = test => head.flatMap((h, i) => fits(i) && test(h, i) ? [i] : []), usual = all(h => /fix|solv|solu(?!ti)|régl|satisf|csat|score|happy/i.test(h) && !WHEN.test(h)), some = usual.length ? usual : all(isNps)
  const own = some.filter(i => /fix|solv|solu|régl/i.test(head[i]) && ASKED.test(head[i])), [found = -1, two] = own.length ? own : some
  const sure = own.length > 0 || !usual.length || /satisf|csat|happy/i.test(head[found]) // only the customer can say it
  const doubt = !sure && head.some((h, i) => i !== found && fits(i) && (ASKED.test(h) || MAYBE.test(h) && !WHEN.test(h)))
  return two === undefined && !doubt ? found : -1
}

function guessColumns({ head, rows }) {
  const values = head.map((_, i) => valuesOf(rows, i)), size = i => values[i].length, few = i => size(i) > 0 && size(i) <= 12, used = new Set()
  const take = (words, fits) => { const i = head.findIndex((h, i) => !used.has(i) && words.test(spaced(h)) && fits(i)); if (i >= 0) used.add(i); return i }
  // Never a number of days. A title with "target" needs a plain yes or no
  const isTime = i => few(i) && !values[i].some(isAmount) && (!/deadline|target|délai|temps/i.test(head[i]) || values[i].some(v => YES.test(v) || NO.test(v)))
  const limit = /\b([oi]n.?time|sla|late\b|temps)|breach|overdue|deadline|target|délai/i, time = take(limit, isTime), fixed = guessAnswer(head, i => few(i) && !used.has(i), (h, i) => NPS.test(h) && middle(values[i], h)?.length > 1)
  used.add(fixed); while (take(limit, size) >= 0); // "SLA (hours)" is not a type
  const named = take(/type|cat[eé]g|reason|motif|subject|sujet|topic|service|produ[ci]t/i, size)
  return { time, fixed, type: named >= 0 ? named : take(/^(?![^]*time)/i, i => size(i) > 1 && size(i) <= 60) }
}

const same = name => name.toLowerCase().replace(/\s+/g, " "), sum = (list, key) => list.reduce((t, x) => t + x[key], 0)

const clear = (answer, none) => answer && !none.has(answer)

// The clear answers, by type ("Wi-Fi" is "WI-FI"). said: every "not fixed" is a plain no. seen: for the squares, 1 for "on time" then 1 for "fixed"
function countFile(rows, pick) {
  const all = { name: "All types", n: 0, open: 0 }, groups = new Map(), seen = [], timed = pick.time >= 0 && pick.timeYes.size > 0
  for (const r of rows) {
    const name = r[pick.type], f = r[pick.fixed], open = !pick.fixedYes.has(f)
    if (!name || !clear(f, pick.fixedNone)) continue
    if (!groups.has(same(name))) groups.set(same(name), { name, n: 0, open: 0 })
    const mine = groups.get(same(name)); if (mine.name === mine.name.toUpperCase()) mine.name = name
    for (const g of [mine, all]) { g.n++; g.open += open }
    if (!timed || clear(r[pick.time], pick.timeNone)) seen.push(+(timed && pick.timeYes.has(r[pick.time])) + (open ? "0" : "1"))
  }
  const finish = g => ({ ...g, few: g.n < FEW, score: pulled(g.open, g.n, all.open / all.n) }), kinds = [...groups.values()].map(finish).sort((a, b) => b.score - a.score)
  const said = valuesOf(rows, pick.fixed).every(v => !clear(v, pick.fixedNone) || pick.fixedYes.has(v) || NO.test(v))
  return { timed, said, seen, all: all.n ? finish(all) : null, kinds, differ: typesDiffer(kinds) }
}

// These lines as 100 squares, fixed first. "Not fixed" is exact, the rounding goes to those fixed late
function hundredSquares(seen) {
  const share = end => Math.round(100 * seen.filter(s => s.endsWith(end)).length / seen.length), open = share("0"), both = share("10"), good = Math.min(share("11"), 100 - open)
  return [["01", 100 - open - good], ["11", good], ["10", both], ["00", open - both]].flatMap(([key, n]) => Array(n).fill(key))
}

// The share of "not fixed" in a type, as if 20 average answers had been added
const pulled = (open, n, mean) => (open + PULL * mean) / (n + PULL)

// The lines to call: "not fixed", worst answer then worst type first. Then, if the types differ, no clear answer, worst type first. Equal lines: always the same random order
function callList(rows, pick, { all, kinds, differ }) {
  const known = new Map(kinds.map(k => [same(k.name), k])), values = valuesOf(rows, pick.fixed), marks = list => [...new Set(list.map(grade))], scale = middle(marks(values), pick.head) ?? middle(marks(values.filter(v => clear(v, pick.fixedNone))))
  const fixed = [...pick.fixedYes], turned = fixed.some(v => /^(no|pas )/i.test(v)) && !values.some(v => isBad(v) && !pick.fixedYes.has(v))
  const far = f => scale && isNumber(grade(f)) ? Math.min(...marks(fixed).filter(isNumber).map(v => Math.abs(v - grade(f)))) : isNumber(f) ? 0 : level(f, turned) // far from the "fixed" scores, or strong words
  const lines = shuffle(rows.flatMap((r, line) => {
    const name = r[pick.type] ?? "", f = r[pick.fixed], silent = !clear(f, pick.fixedNone); if (silent ? !name : pick.fixedYes.has(f)) return []
    if (!known.has(same(name))) known.set(same(name), { name, score: name ? all.open / all.n : -1 }) // no answer yet about this type: the average. No type: last
    const { name: type, score } = known.get(same(name)); return [{ line, silent, type, far: silent ? 0 : far(f), score: differ ? score : 0 }]
  }), random(311)).sort((a, b) => a.silent - b.silent || b.far - a.far || b.score - a.score)
  return differ || lines.every(l => l.silent) ? lines : lines.filter(l => !l.silent)
}

// The visitor's own lines, after the order of the calls and the reason
const callFile = ({ raw, cut }, lines, said = true) => "\uFEFF" + [["call order", "why", raw[0]], ...lines.map(({ line, silent }, i) => [i + 1, silent ? "no clear answer" : (said ? "said" : "counted as") + " not fixed", raw[line + 1]])].map(l => l.join(cut)).join("\r\n") + "\r\n"

const countBy = (list, key) => list.reduce((map, x) => map.set(key(x), (map.get(key(x)) ?? 0) + 1), new Map())
function many(n) { return n.toLocaleString("en-US") }

// What these lines hold, worst first: 3,680 with no answer, 17 answered “3”. Nothing if all the same
function holds(rows, lines, col) {
  const what = ({ line }) => { const v = rows[line][col]; return v ? `“${v}”` : "with no answer" }, far = new Map(lines.map(l => [what(l), l.far]))
  const kinds = [...countBy(lines, what)].sort((a, b) => far.get(b[0]) - far.get(a[0]) || b[1] - a[1]), rest = sum(kinds.slice(3), 1)
  return (kinds.length < 2 ? "" : kinds.slice(0, 3).map(([what, n]) => many(n) + " " + what).join(", ") + (rest ? `, ${many(rest)} other` : "")).replace("“", "answered “")
}

// Do the types differ, or is it chance? A chi-square test at 1 % (Wilson-Hilferty). The rare types count as one
function typesDiffer(kinds) {
  const n = sum(kinds, "n"), p = sum(kinds, "open") / n, big = kinds.filter(k => k.n * Math.min(p, 1 - p) >= 5), rare = kinds.filter(k => !big.includes(k))
  const groups = rare.length ? [...big, { n: sum(rare, "n"), open: sum(rare, "open") }] : big, free = groups.length - 1
  if (n < FEW || free < 1) return false
  const chi = groups.reduce((t, k) => t + (k.open - k.n * p) ** 2 / (k.n * p * (1 - p)), 0), v = 2 / (9 * free)
  return (Math.cbrt(chi / free) - 1 + v) / Math.sqrt(v) > 2.326
}

// Would this order have worked? Learn it on a random half of the answers, call a share of the other half, 100 times. Ties are shuffled: kinds knows the hidden half
function timesRandom(kinds, share) {
  const n = sum(kinds, "n"), half = n >> 1, calls = Math.max(1, Math.round(share * (n - half))), rounds = Math.ceil(Math.min(100, 5e6 / n)), dice = random(311)
  const answers = kinds.flatMap((k, i) => Array.from({ length: k.n }, (_, j) => [i, j < k.open])); let found = 0
  for (let round = 0; round < rounds; round++) {
    shuffle(answers, dice)
    const [learn, test] = [0, 0].map(() => kinds.map(() => ({ n: 0, open: 0 })))
    answers.forEach(([i, open], at) => { const g = (at < half ? learn : test)[i]; g.n++; g.open += open })
    const mean = sum(learn, "open") / half, order = shuffle(learn.map((g, i) => [pulled(g.open, g.n, mean), test[i]]), dice).sort((a, b) => b[0] - a[0]); let left = calls
    for (const [, g] of order) { const take = Math.min(left, g.n); if (take) found += g.open * take / g.n; left -= take }
  }
  return found / rounds / calls / (sum(kinds, "open") / n)
}

// That test in words: how it was made, what it found, then how many calls that means here. PROTOCOL.md explains the 1,000
function testedOn(kinds, silent) {
  const n = sum(kinds, "n"), calls = Math.round(silent / 10); if (n < 200) return "With fewer than 200 answers, this order cannot be tested on your own file."
  const times = timesRandom(kinds, .1), found = times < 1.05 ? "did no better than" : n < 1000 ? "found more “not fixed” than" : `found about ${times.toFixed(1)} times as many “not fixed” as`
  return `We tested this order on half of your answers, with one call for ten customers: it ${found} random calls.${calls > 1 ? ` For your customers with no clear answer, one in ten is ${many(calls)} calls.` : ""}`
}

const named = list => `“${list[0].name}”` + (list.length > 2 ? ` and ${list.length - 1} others` : list.length === 2 ? ` and “${list[1].name}”` : "")

// What these calls are made of. "Look at the process" only when every other type with enough answers clearly does better
function madeOf(calls, kinds) {
  const kind = t => kinds.find(k => k.name === t.name), mix = [...countBy(calls, l => l.type)].map(([name, n]) => ({ name, n })), unknown = mix.filter(t => !kind(t)), rest = mix.length - 3
  const label = t => `“${t.name}”` + (kind(t)?.n < NONE ? ` (fewer than ${NONE} answers, too few to be sure)` : ""), note = unknown.length ? ` No clear answer yet about ${named(unknown)}: placed at the average.` : ""
  if (mix.length > 1) return `In this order: ${mix.slice(0, 3).map(t => `${many(t.n)} ${label(t)}`).join(", then ")}${rest > 0 ? `, then ${rest} other type${rest > 1 ? "s" : ""}` : ""}.` + note
  if (calls.length === 1) return `It is ${label(mix[0])}.` + note
  const first = kind(mix[0]), enough = kinds.filter(k => first?.n >= NONE && k !== first && !k.few), close = enough.filter(k => !typesDiffer([first, k]))
  return `All ${many(calls.length)} are ${label(mix[0])}${close.length ? `. Your answers do not separate it from ${named(close)} yet.` : !enough.length || first.few ? "." : ": look at the process, not only at the calls."}` + note
}

// The range that should hold the real share 9 times in 10 (Wilson)
function likely(open, n) {
  const z = 1.645, p = open / n, middle = p + z * z / 2 / n, side = z * Math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)
  return [middle - side, middle + side].map(v => 100 * v / (1 + z * z / n))
}

// Few answers, and a range that reaches the worst share
const asBad = (k, worst) => k.few && k.n >= NONE && !worst.few && likely(k.open, k.n)[1] >= 100 * worst.open / worst.n
function alsoBad(calls, kinds) {
  const list = kinds.filter(k => asBad(k, kinds[0]) && !calls.some(l => l.type === k.name))
  return list.length ? ` ${named(list)} may be as bad, with ${list.length > 1 ? `fewer than ${FEW} answers each` : `only ${list[0].n} answers`}.` : ""
}

const random = seed => () => (seed = seed * 16807 % 2147483647) / 2147483647
function shuffle(list, dice) { for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(dice() * (i + 1)); [list[i], list[j]] = [list[j], list[i]] } return list }

// 5,000 requests to a fictional parcel company, 1,200 with an answer, always the same
function sampleCsv() {
  const kinds = [["Parcel not received", 280, .82, .45, 890], ["Damaged item", 170, .91, .33, 480], ["Refund request", 230, .88, .57, 690], ["Wrong item sent", 120, .64, .72, 410], ["Change of address", 215, .58, .9, 740], ["Copy of an invoice", 163, .97, .95, 530], ["Lost gift card", 22, .77, .36, 60]]
  const dice = random(311), yes = share => dice() < share ? "yes" : "no"
  const rows = kinds.flatMap(([kind, answered, time, fixed, quiet]) => Array.from({ length: answered + quiet }, (_, i) => [kind, yes(time), i < answered ? yes(fixed) : ""]))
  return ["ticket,reason,closed on time,fixed", ...shuffle(rows, dice).map((r, i) => [`T-${1001 + i}`, ...r].join(","))].join("\n") + "\n"
}
