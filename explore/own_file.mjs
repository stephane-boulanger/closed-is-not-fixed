// The checks of the call list from a visitor's own file (PROTOCOL.md): the page's own functions, on real answers closed before September 2021.
// usage: node explore/own_file.mjs [seed]
import { readFileSync } from "node:fs"

const F = new Function(readFileSync("page/own.js", "utf8") + "; return { readCsv, countFile, callList, timesRandom, likely, random, shuffle }")()
const DRAWS = 100, dice = F.random(+process.argv[2] || 311), pick = { type: 0, time: -1, timeYes: new Set(), fixed: 1, fixedYes: new Set(["yes"]), fixedNone: new Set() }
const percent = (n, of) => (100 * n / of).toFixed(1) + "%", mean = list => list.reduce((a, b) => a + b, 0) / list.length

// One line per answered request, by year ending in August; a request with two different answers is left out, as in src/gap.py
const { head, rows } = F.readCsv(readFileSync("data/raw/survey.csv", "utf8")), [id, type, closed, fixed] = ["sr_number", "sr_type_desc", "date_closed", "csr_svy_rslvd"].map(name => head.indexOf(name))
const answers = new Map(), twice = new Set()
for (const r of rows) {
  const said = r[fixed].toLowerCase(), day = r[closed].slice(0, 10)
  if (day < "2015-10-01" || day >= "2021-09-01" || !["yes", "no"].includes(said)) continue
  if (answers.has(r[id]) && answers.get(r[id])[1] !== said) twice.add(r[id])
  answers.set(r[id], [r[type], said, +day.slice(0, 4) + (day.slice(5, 7) >= "09")])
}
for (const key of twice) answers.delete(key)
const years = Object.values(Object.groupBy(answers.values(), r => r[2]))
console.log(answers.size, "answers, by year:", years.map(y => y.length).join(", "))

const unhappy = lines => lines.filter(r => r[1] === "no").length / lines.length

// n answers shown to the page, all the others hidden, and the list the page makes of the hidden ones. weight: how much more often an unhappy resident answers
function draw(year, n, weight = 1) {
  const order = F.shuffle([...year], dice).map(r => [dice() ** (1 / (r[1] === "no" ? weight : 1)), r]).sort((a, b) => b[0] - a[0]).map(([, r]) => r)
  const shown = order.slice(0, n), hidden = order.slice(n), found = F.countFile(shown, pick), list = F.callList(hidden.map(r => [r[0], ""]), pick, { ...found, differ: true })
  return { shown, hidden, found, list, offered: found.differ }
}
const draws = (n, weight) => years.flatMap(year => Array.from({ length: DRAWS }, () => draw(year, n, weight)))

// The figure "about N times as many" for a draw, next to what the hidden residents really said
function figures(d) {
  const real = calls => unhappy(d.list.slice(0, calls).map(l => d.hidden[l.line])) / unhappy(d.hidden)
  // the same for 100 calls: a smaller share than the one in ten of the rule
  const hundred = d.shown.length < 1000 ? null : F.timesRandom(d.found.kinds, 100 / d.hidden.length) - real(100)
  return { ...d, figure: F.timesRandom(d.found.kinds, .1), real: real(Math.round(d.hidden.length / 10)), hundred }
}

for (const n of [200, 500, 1000]) {
  const all = draws(n).map(figures), offered = all.filter(d => d.offered)
  const shuffled = all.filter(d => { const said = F.shuffle(d.shown.map(r => r[1]), dice); return F.countFile(d.shown.map((r, i) => [r[0], said[i]]), pick).differ })
  const ranges = all.flatMap(d => d.found.kinds.filter(k => k.n >= 10).flatMap(k => { const rest = d.hidden.filter(r => r[0] === k.name); if (rest.length < 100) return []; const [low, high] = F.likely(k.open, k.n), real = 100 * unhappy(rest); return [real >= low && real <= high] }))
  console.log(`\n${n} answers, ${all.length} draws`)
  console.log(`  "the types differ": ${percent(offered.length, all.length)} of the real files, ${percent(shuffled.length, all.length)} once the answers are shuffled`)
  console.log(`  figure shown: ${mean(offered.map(d => d.figure)).toFixed(2)} times on average, real ${mean(offered.map(d => d.real)).toFixed(2)}; within 0.3 of its real figure in ${percent(offered.filter(d => Math.abs(d.figure - d.real) <= .3).length, offered.length)} of the draws; by year, shown and real: ${years.map((_, y) => { const mine = all.slice(y * DRAWS, y * DRAWS + DRAWS).filter(d => d.offered); return mean(mine.map(d => d.figure)).toFixed(2) + "/" + mean(mine.map(d => d.real)).toFixed(2) }).join(", ")}`)
  if (n === 1000) console.log(`  for 100 calls and not one in ten: within 0.3 in ${percent(offered.filter(d => Math.abs(d.hundred) <= .3).length, offered.length)} of the draws`)
  console.log(`  the list beats calling at random in ${percent(offered.filter(d => d.real > 1).length, offered.length)}`)
  console.log(`  "likely between" holds the hidden share in ${percent(ranges.filter(Boolean).length, ranges.length)} of ${ranges.length} cases`)
  for (const [name, weight] of [["twice", 2], ["half", .5]]) { const biased = draws(n, weight).map(figures).filter(d => d.offered); console.log(`  unhappy residents answer ${name} as often: shown ${mean(biased.map(d => d.figure)).toFixed(2)}, real ${mean(biased.map(d => d.real)).toFixed(2)}`) }
}
