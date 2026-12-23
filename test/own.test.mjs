import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"
import { forecast } from "../explore/forecast_calls.mjs"

const source = readFileSync(new URL("../page/own.js", import.meta.url), "utf8")
const names = "flipOrder, decode, readCsv, guessYes, guessNeither, guessColumns, countFile, callList, callFile, holds, typesDiffer, timesRandom, testedOn, madeOf, likely, random, shuffle, sampleCsv"
const { flipOrder, decode, readCsv, guessYes, guessNeither, guessColumns, countFile, callList, callFile, holds, typesDiffer, timesRandom, testedOn, madeOf, likely, random, shuffle, sampleCsv } = new Function(`${source}; return { ${names} }`)()
// Reads a file as the page does before the visitor touches anything
function opened(text) {
  const file = readCsv(text), g = guessColumns(file), values = c => [...new Set(file.rows.map(r => r[c]).filter(Boolean))]
  const pick = { ...g, timeYes: new Set(guessYes(values(g.time), file.head[g.time], false)), fixedYes: new Set(guessYes(values(g.fixed), file.head[g.fixed])), fixedNone: new Set(guessNeither(values(g.fixed))) }, found = countFile(file.rows, pick)
  // list: what the page shows. said and quiet: the lines of each group, as if the types did differ
  const lines = silent => callList(file.rows, pick, { ...found, differ: true }).filter(l => l.silent === silent).map(l => l.line).sort((a, b) => a - b)
  return { file, pick, found, ...found.all ? { list: callList(file.rows, pick, found), said: lines(false), quiet: lines(true) } : {} }
}
const answered = (...types) => types.flatMap(([type, no, yes]) => [...Array(no).fill(type + ",no"), ...Array(yes).fill(type + ",yes")])
const guessed = text => opened(text).found

test("as many squares flip as points missed, from the guess to the real answer", () => {
  assert.deepEqual([flipOrder(5, 2), flipOrder(2, 5), flipOrder(29, 29)], [[4, 3, 2], [2, 3, 4], []])
  // the two types of the opening, with the figures of the built page: squares 0 to real - 1 are fixed
  const kinds = JSON.parse(readFileSync(new URL("../page/index.html", import.meta.url), "utf8").match(/const D = (\{.*\}), \$ = id/)[1]).kinds
  for (const [name, onTime, real] of [["Litter on private property", 94, 29], ["Missing street sign", 29, 84]]) {
    const t = kinds.find(k => k.name === name).tickets
    assert.deepEqual([t["11"] + t["10"], t["11"] + t["01"]], [onTime, real])
    for (let guess = 0; guess <= 100; guess++) {
      const flips = flipOrder(guess, real), fixed = new Set(Array.from({ length: guess }, (_, i) => i))
      for (const i of flips) fixed.has(i) ? fixed.delete(i) : fixed.add(i)
      assert.equal(flips.length, Math.abs(guess - real)); assert.deepEqual([...fixed].sort((a, b) => a - b), Array.from({ length: real }, (_, i) => i))
    }
  }
})
test("reads quotes, line breaks inside quotes, and any separator or line ending", () => {
  assert.deepEqual(readCsv('\uFEFFa;b\r\n"x; ""y""";"two\nlines"\r\n\r\n').rows, [['x; "y"', "two\nlines"]])
  assert.deepEqual(readCsv("a\tb\r1\t2\r3\t").rows, [["1", "2"], ["3", ""]])
  assert.deepEqual(readCsv(""), { head: [], rows: [], raw: [], cut: "," })
})
test("guesses columns and yes values, in English and in French", () => {
  assert.deepEqual(guessColumns(readCsv("id,reason,closed on time,fixed\n1,a,yes,no\n2,b,no,yes")), { time: 2, fixed: 3, type: 1 })
  assert.deepEqual(guessColumns(readCsv("Motif;Dans les délais;Résolu\na;oui;non\nb;non;oui")), { time: 1, fixed: 2, type: 0 })
  assert.deepEqual(guessYes(["Oui", "Non"]), ["Oui"])
  assert.deepEqual(guessYes(["5", "1", "3", "4", "2"]), ["5", "4"])
  assert.deepEqual(guessYes(["blue", "red"]), [])
})
test("never guesses on a column that says the opposite, or on a number of days", () => {
  for (const head of ["SLA breached", "Unresolved", "not_fixed", "Not on time", "Unsatisfied", "En retard", "Non résolu"]) assert.deepEqual(guessYes(["Yes", "No"], head), [], head)
  for (const head of ["On time", "Fixed", "Resolved", "Satisfied", "Résolu", "Notified on time", "Fixed (yes/no)", "Closed on time or not", "Résolu ou non", "Réglé (oui/non)"]) assert.deepEqual(guessYes(["Yes", "No"], head), ["Yes"], head)
  assert.deepEqual(guessYes(["3", "5", "10"], "SLA (days)", false), [])
})
test("never guesses on a score whose title says that low is good: the visitor chooses", () => {
  const five = ["1", "2", "3", "4", "5"]
  for (const head of ["customer effort score", "Effort_Score", "How difficult was it?", "score (1 = best)", "Score (1=best, 5=worst)", "1 is the best"]) assert.deepEqual(guessYes(five, head), [], head)
  for (const head of ["csat score", "score (5 = best)", "Score, 1 = worst, 5 = best", "NPS 1-10 (10 = best)", "ease score"]) assert.deepEqual(guessYes(five, head), ["4", "5"], head)
})
test("a score keeps its scale when nobody gave the lowest marks", () => { assert.deepEqual(guessYes(["3", "4", "5"]), ["4", "5"]) })
test("a score with words in it is read the right way up, and the words and the middle are no clear answer", () => {
  for (const silent of ["Not rated", "No response", "Refused"]) {
    const { pick, said, quiet } = opened("type,csat score\na,1\na,2\na,3\na,4\na,5\na," + silent)
    assert.deepEqual([[...pick.fixedYes], said, quiet], [["4", "5"], [0, 1], [2, 5]], silent)
  }
  for (const unsure of [["1", "2"], ["1", "2", "Not rated"], ["1 - Bad", "2", "3", "4", "5 - Good"]]) assert.deepEqual(guessYes(unsure), []) // the visitor is asked
  assert.deepEqual(guessYes(["0", "1"]), ["1"])
})
test("a number that may be a code for no answer is never read as a score: the visitor is asked", () => {
  const five = ["1", "2", "3", "4", "5"]
  for (const values of [[...five, "99"], ["98", ...five, "99"], [...five, "9"], [...five, "8", "9"], [...five, "6", "7", "9"], [...five, "-1"], ["1", "2", "99"], ["1", "0", "-1"], ["1", "-1"], ["yes", "no", "99"], ["yes", "no", "98", "99"]]) assert.deepEqual(guessYes(values), [], values.join())
  for (const some of [["1", "3", "4", "5"], ["1", "2", "4", "5"]]) assert.deepEqual(guessYes(some), ["4", "5"]) // nobody gave a 2, or a 3
  assert.deepEqual(guessYes(["0", "3", "5", "6", "7", "8", "9", "10"]), ["6", "7", "8", "9", "10"]); assert.deepEqual(guessYes(["yes", "no", "1", "0"]), ["yes", "1"])
})
test("the usual ways to write no answer, and the neutral ones, are never a no", () => {
  for (const silent of ["N.A.", "#N/A", "NaN", "(blank)", "[NULL]", "--", "??", "I don't know", "I don’t know", "Unknown", "No response", "No reply", "No opinion", "Not answered", "Unanswered", "Not rated", "Not sure", "Prefer not to say", "Skipped", "Pending", "Unoffered", "Offered", "nsp", "Je ne sais pas", "Sans avis", "Neutral", "Neither satisfied nor dissatisfied"]) {
    const { said, quiet } = opened(`type,satisfied\na,yes\na,no\na,${silent}`); assert.deepEqual([said, quiet], [[1], [2]], silent)
  }
  for (const said of ["No", "Not fixed", "Not at all", "Not satisfied", "Partly", "Dissatisfied", "Nothing done"]) assert.deepEqual(opened(`type,satisfied\na,yes\na,${said}`).said, [1], said)
  const file = readCsv("type,score\na,Good\na,Bad\na,Maybe"), pick = { type: 0, time: -1, fixed: 1, fixedYes: new Set(["Good"]), fixedNone: new Set(["Maybe"]) } // what the visitor chose
  assert.deepEqual([countFile(file.rows, pick).all.n, callList(file.rows, pick, countFile(file.rows, pick)).map(l => l.line)], [2, [1]])
})
test("the answer is the customer's column, never the company's code or a number of days, and the visitor chooses between two", () => {
  const picked = (head, line = "1,a,x,3,yes") => { const { head: titles, rows } = readCsv(head + "\n" + line); return titles[guessColumns({ head: titles, rows }).fixed] }
  assert.equal(picked("ticket,category,resolution,resolution_days,customer satisfied"), "customer satisfied")
  for (const days of ["resolution_days", "days to fix"]) assert.equal(picked(`ticket,category,depot,${days},customer satisfied`), "customer satisfied")
  assert.equal(picked("ticket,category,depot,CSAT 1-5,Q3. Was your issue resolved?"), "Q3. Was your issue resolved?")
  assert.equal(picked("ticket,category,resolved,days,customer satisfied"), undefined)
  assert.equal(picked("ticket,category,resolution,date solved,agent"), undefined)
  for (const two of ["solved,survey answer", "resolved,customer feedback", "resolved,survey rating", "Resolved,Customer rating", "Resolved by customer service,CSAT", "Résolu,Avis client", "Résolu,Note", "solved,How was your experience?", "solved,Was your issue resolved the first time?"]) assert.equal(picked("ticket,category," + two, "1,a,yes,no"), undefined, two)
  for (const [one, other] of [["fixed", "customer segment"], ["fixed", "client"], ["fixed", "response time"], ["CSAT", "customer feedback"], ["FCR (customer says solved)", "branch"], ["Votre problème est-il résolu ?", "Note"]]) assert.equal(picked(`ticket,category,${one},${other}`, "1,a,yes,no"), one)
  assert.equal(picked("ticket,category,customer contacted", "1,a,yes"), undefined) // alone, such a title is not enough
})
test("one damaged character does not break the accents of the whole file", () => {
  const text = "type,nom,fixed\nColis abîmé,René,No\nRetard,Jos\uFFFD,No\n", bytes = [...new TextEncoder().encode(text)]
  for (const t of [text, "Jos\uFFFD"]) assert.equal(decode(new TextEncoder().encode(t)), t) // the "\uFFFD" was already in the file
  assert.equal(decode(new Uint8Array([...bytes, 0xE9])), text + "\uFFFD")
  assert.equal(decode(new Uint8Array([...new TextEncoder().encode("Zo"), 0xE9, ..."\nFran".split("").map(c => c.charCodeAt()), 0xE7, 0x6F, 0x69, 0x73])), "Zoé\nFrançois") // the old Windows code page
  assert.equal(decode(new Uint8Array([0xFF, 0xFE, 0x61, 0, 0xE9, 0])), "aé")
})
test("an empty answer is never counted as a no: it goes to the list of requests with no clear answer", () => {
  const { found, said, quiet } = opened("type,on time,fixed\na,yes,yes\na,yes,no\na,yes,N/A\na,yes,Don't know\na,no,-")
  assert.equal(found.all.notFixed, 50); assert.deepEqual([said, quiet], [[1], [2, 3, 4]])
})
test("reads the first line that Excel adds", () => { assert.deepEqual(readCsv("sep=;\r\na;b\r\n1;2").head, ["a", "b"]) })
test("counts by type, leaves out empty cells, and ranks rare types carefully", () => {
  const rows = [...Array(100).fill("a,yes,no"), ...Array(100).fill("b,no,yes"), "c,yes,no", "d,,yes", ",yes,yes"]
  const r = guessed("type,on time,fixed\n" + rows.join("\n"))
  assert.deepEqual([r.all.n, r.all.seen, r.all.both], [202, 201, 101])
  assert.deepEqual(r.kinds.map(k => k.name), ["a", "c", "d", "b"]); assert.equal(r.kinds[1].few, true)
})
test("a half-empty on-time column never changes the ranking, and only the lines that say it are counted as on time", () => {
  const lines = Array.from({ length: 200 }, (_, i) => ["a", i < 10 ? "yes" : "", i % 5 ? "no" : "yes"]).concat(Array.from({ length: 200 }, (_, i) => ["b", "", i % 5 ? "yes" : "no"]))
  const { all, kinds } = guessed("type,on time,fixed\n" + lines.map(l => l.join(",")).join("\n")), without = guessed("type,fixed\n" + lines.map(l => l[0] + "," + l[2]).join("\n"))
  assert.deepEqual(kinds, without.kinds); assert.deepEqual([all.n, all.seen, all.both, without.all.seen], [400, 10, 8, 0])
})
test("a type named like a built-in word is only a name", () => {
  assert.deepEqual(guessed("type,on time,fixed\n__proto__,yes,no\nconstructor,yes,yes").kinds.map(k => k.n), [1, 1])
})
test("a downloaded line is the visitor's own line, with the order of the calls and the reason in front", () => {
  const lines = ['"Broken; again";  spaces  ;n/a;"two\nlines"', 'Late;"said ""no""";No;', "Broken; again;Don't know;x"], { file } = opened("\uFEFFreason;text;fixed;more\r\n" + lines.join("\r\n") + "\r\n")
  assert.equal(callFile(file, [{ line: 1, silent: false }, { line: 0, silent: true }, { line: 2, silent: true }]), "\uFEFFcall order;why;reason;text;fixed;more\r\n1;said not fixed;" + lines[1] + "\r\n2;no clear answer;" + lines[0] + "\r\n3;no clear answer;" + lines[2] + "\r\n")
})
test("the calls are spent on those who said no, then on those with no clear answer, worst types first; a type without answers gets the average", () => {
  const { found, list, said } = opened("type,fixed\n" + [...answered(["a", 27, 3], ["b", 12, 18], ["c", 3, 27]), "c,", "new,", "b,", "a,", "NEW,", "A,", ",no", ",?"].join("\n")), runs = l => l.map(c => c.type).filter((type, i, all) => type !== all[i - 1])
  assert.equal(found.differ, true); assert.equal(said.length, 27 + 12 + 3 + 1) // the last one has no type, but the customer did say no
  assert.deepEqual([list.length, list.findIndex(l => l.silent)], [49, 43]); assert.deepEqual([runs(list.slice(0, 43)), runs(list.slice(43))], [["a", "b", "c", ""], ["a", "new", "b", "c"]])
  assert.deepEqual(list.slice(43, 45).map(l => l.line).sort(), [93, 95])
})
test("the worst score comes first, then the worst type, also on a scale where 5 is the worst", () => {
  const rows = Array.from({ length: 600 }, (_, i) => [i % 2 ? "good type" : "bad type", String(i % 2 ? 1 + i % 5 : 1 + i % 3)]), order = (fixed, none = ["3"]) => {
    const pick = { type: 0, time: -1, fixed: 1, fixedYes: new Set(fixed), fixedNone: new Set(none) }, found = countFile(rows, pick), calls = callList(rows, pick, found).filter(l => !l.silent)
    return [found.differ, ...new Set(calls.map(l => rows[l.line][1] + " " + l.type))] }
  assert.deepEqual(order(["4", "5"]), [true, "1 bad type", "1 good type", "2 bad type", "2 good type"])
  assert.deepEqual(order(["1", "2"]), [true, "5 good type", "4 good type"])
  assert.deepEqual(order(["5"], ["4"]).slice(1).map(l => l[0]), ["1", "1", "2", "2", "3", "3"])
})
test("a longer list starts with the same lines, and equal lines do not keep the order of the file", () => {
  const { file, pick, found, list } = opened(sampleCsv()), again = callList(file.rows, pick, found), text = n => callFile(file, list.slice(0, n))
  assert.deepEqual(list, again); assert.ok(text(600).startsWith(text(100))); assert.equal(new Set(list.map(l => l.line)).size, list.length)
  const first = list.slice(0, 100).map(l => l.line); assert.notDeepEqual(first, [...first].sort((a, b) => a - b))
})
test("when the types do not differ, the list holds only those who said no", () => {
  const { found, list, said, quiet } = opened("type,fixed\n" + [...answered(["a", 30, 70], ["b", 31, 69]), "a,", "b,"].join("\n"))
  assert.deepEqual([found.differ, list.length, said.length, quiet.length, list.some(l => l.silent)], [false, 61, 61, 2, false])
})
test("when nobody said no, the list holds only those with no clear answer", () => {
  const { list, quiet } = opened("type,fixed\n" + [...answered(["a", 0, 100], ["b", 0, 100]), "a,", "b,", "b,?", ",", ",?"].join("\n"))
  assert.deepEqual([list.map(l => l.line).sort(), list.every(l => l.silent)], [quiet, true]); assert.deepEqual(quiet, [200, 201, 202])
})
test("names what a group of lines really holds", () => {
  const { file, pick, said, quiet } = opened("type,csat score\n" + ["1", "2", "2", "3", "", "", "", "n/a", "4", "5"].map(v => "a," + v).join("\n")), text = lines => holds(file.rows, lines.map(line => ({ line })), pick.fixed)
  assert.deepEqual([text(said), text(quiet), text([4, 5]), text([1, 2])], ["2 answered “2”, 1 answered “1”", "3 empty, 1 answered “3”, 1 “n/a”", "all empty", "all answered “2”"])
  assert.equal(text([0, 1, 2, 3, 4, 5, 6, 7]), "3 empty, 2 answered “2”, 1 answered “1”, 2 other")
})
test("a type written in capitals is the same type", () => { assert.deepEqual(guessed("type,fixed\nWI-FI,no\nWi-Fi,yes\nwi-fi,no\nSLA,yes").kinds.map(k => [k.name, k.n]), [["Wi-Fi", 3], ["SLA", 1]]) })
test("a file without an on-time column, or with one the visitor has not read yet, still gives a result", () => {
  const none = opened("L1_REASON,target_date,problem_solved\n" + Array.from({ length: 13 }, (_, i) => `Slow,day ${i},${i % 2 ? "Completely" : "Partly"}`).join("\n"))
  assert.deepEqual([none.pick.time, none.found.timed, none.found.all.n, none.list.length], [-1, false, 13, 7])
  const unread = opened("Category,Target time breached,Satisfied?\nNoise,No,No\nNoise,,Yes")
  assert.deepEqual([unread.pick.time, unread.found.timed, unread.found.all.n], [1, false, 2])
  for (const [head, col] of [["is_late", 1], ["Overdue?", 1], ["SLA breach", 1], ["Template", -1]]) assert.equal(guessColumns(readCsv(`type,${head},fixed\na,yes,no`)).time, col, head)
})
test("types differ only when chance cannot easily explain the gaps", () => {
  const kinds = (...list) => list.map(([open, n]) => ({ open, n })), { kinds: real } = guessed(sampleCsv()), answers = real.flatMap(k => Array.from({ length: k.n }, (_, i) => i < k.open)), dice = random(7)
  assert.equal(typesDiffer(real), true); assert.equal(typesDiffer(kinds([15, 39], [12, 37], [12, 40], [12, 41], [10, 35], [18, 67], [8, 41])), false)
  for (const few of [kinds([2, 2], [0, 2]), kinds([30, 60]), kinds([0, 50], [0, 50]), kinds([50, 50], [50, 50])]) assert.equal(typesDiffer(few), false)
  let wrong = 0; for (let i = 0; i < 400; i++) { shuffle(answers, dice); let at = 0; wrong += typesDiffer(real.map(k => ({ n: k.n, open: answers.slice(at, at += k.n).filter(Boolean).length }))) }
  assert.ok(wrong <= 12, `${wrong} of 400 shuffled files`)
})
test("the test of the order is told as a past test, for the share that was checked, with a figure from 1,000 answers only", () => {
  const kinds = n => [{ n, open: .8 * n }, { n, open: .4 * n }, { n: 2 * n, open: .2 * n }], flat = [{ n: 500, open: 150 }, { n: 500, open: 150 }], test = "Tested on half of your own answers: calling one request in ten, worst types first, ", tenth = " One in ten of your 3,800 with no clear answer is 380."
  assert.equal(testedOn(kinds(300), 3800), test + "found about 2.3 times as many “not fixed” as calling at random." + tenth)
  assert.equal(testedOn(kinds(100), 3800), test + "found more “not fixed” than calling at random." + tenth); assert.match(testedOn(kinds(40), 3800), /cannot be tested/)
  assert.equal(testedOn(flat, 3800), test + "did no better than calling at random."); assert.equal(testedOn(kinds(100), 3), test + "found more “not fixed” than calling at random.")
})
test("the test of the list never uses the answers it hides: with answers at random, it finds no gain", () => {
  const dice = random(5); let total = 0
  for (let i = 0; i < 200; i++) total += timesRandom(countFile(Array.from({ length: 200 }, () => ["type " + Math.floor(dice() * 60), dice() < .3 ? "no" : "yes"]), { type: 0, time: -1, fixed: 1, fixedYes: new Set(["yes"]), fixedNone: new Set() }).kinds, .1)
  assert.ok(Math.abs(total / 200 - 1) < .05, `${total / 200} times, for 1`)
})
test("says what the first calls are made of, and blames the process only when no other type may be as bad", () => {
  const calls = (...list) => list.flatMap(([type, n]) => Array(n).fill({ type })), kinds = (...list) => list.map(([name, n, open]) => ({ name, n, open, few: n < 30 }))
  const apart = kinds(["a", 200, 160], ["b", 200, 80], ["c", 10, 8]), equal = kinds(["a", 200, 90], ["b", 200, 85], ["c", 200, 80], ["d", 200, 79], ["e", 200, 10])
  assert.equal(madeOf(calls(["a", 100]), apart), "All 100 are “a”: look at the process, not only at the calls. “c” has too few answers to compare.")
  assert.equal(madeOf(calls(["a", 100]), equal), "All 100 are “a”, but “b” and 2 others may be as bad."); assert.equal(madeOf(calls(["a", 9]), equal.slice(0, 2)), "All 9 are “a”, but “b” may be as bad.")
  const rare = (...list) => madeOf(calls(["a", 9]), kinds(["a", 200, 150], ["b", 200, 80], ...list)).split("calls. ")[1] ?? "" // a type with few answers is named only when its range reaches 75%
  assert.deepEqual([rare(["c", 22, 15]), rare(["c", 22, 8]), rare(["c", 22, 15], ["d", 2, 1])], ["“c” has too few answers to compare.", "", "“c” and “d” have too few answers to compare."])
  assert.equal(madeOf(calls(["c", 100]), kinds(["c", 20, 20], ["b", 200, 40])), "All 100 are “c”.") // 20 answers are too few to blame a process
  assert.equal(madeOf(calls(["c", 100]), kinds(["c", 20, 10], ["b", 200, 80], ["d", 9, 4])), "All 100 are “c”, but “b” may be as bad.")
  assert.equal(madeOf(calls(["a", 1200], ["b", 1]), apart), "In this order: 1,200 “a”, then 1 “b”."); assert.equal(madeOf(calls(["a", 1]), apart), "It is “a”.")
  assert.equal(madeOf(calls(["a", 1], ["b", 1], ["c", 1], ["d", 1]), equal), "In this order: 1 “a”, then 1 “b”, then 1 “c”, then 1 other type.")
  assert.equal(madeOf(calls(["a", 40], ["new", 60]), apart), "In this order: 40 “a”, then 60 “new”. No clear answer yet about “new”: placed at the average.")
})
test("the likely range is wide with few answers and stays between 0 and 100", () => {
  const range = (open, n) => likely(open, n).map(Math.round)
  assert.deepEqual([range(15, 39), range(150, 390), range(0, 5), range(5, 5)], [[27, 52], [35, 43], [0, 35], [65, 100]])
})
test("the sample is fictional, always the same, and 600 calls reach both groups", () => {
  assert.equal(sampleCsv(), sampleCsv())
  const { file, found, list, said, quiet } = opened(sampleCsv()), calls = list.slice(0, 600), silent = calls.filter(l => l.silent), kind = n => callFile(file, list.slice(0, n)).split("\r\n").slice(1, -1).map(l => l.split(",")[1])
  assert.deepEqual([file.rows.length, found.all.n, quiet.length, found.kinds.length, found.kinds.filter(k => k.few).length], [5000, 1200, 3800, 7, 1])
  assert.deepEqual([said.length, silent.length, calls.findIndex(l => l.silent), calls[0].type], [478, 122, 478, "Damaged item"])
  assert.deepEqual([kind(100), kind(600)], [Array(100).fill("said not fixed"), [...Array(478).fill("said not fixed"), ...Array(122).fill("no clear answer")]])
  assert.ok(readFileSync(new URL("../README.md", import.meta.url), "utf8").includes(`Its first ${calls.length} calls are the ${said.length} customers who said "not fixed", then ${silent.length} of the ${quiet.length.toLocaleString("en-US")} with no clear answer`))
  assert.equal(madeOf(silent, found.kinds), "All 122 are “Damaged item”: look at the process, not only at the calls. “Lost gift card” has too few answers to compare."); assert.match(testedOn(found.kinds, 3800), /about \d\.\d times/)
})
test("the forecast that failed its check counts what its rule says, on an example done by hand", () => {
  // a: 20 answers, all "not fixed", pulled to 0.75. new: no answer, so the average, 0.5. Expected: 4 x 0.75 + 6 x 0.5 = 6
  // variance of a: 4 x 0.1875 + 16 x (0.1875 / 40 + 0.0625) = 1.825; of new: 6 x 0.25 + 36 x 0.25 / 20 = 1.95. 1.645 x the root of 3.775 = 3.196, so 2.804 to 9.196
  const found = { all: { n: 60, open: 30 }, kinds: [{ name: "a", n: 20, open: 20, score: .75 }] }, calls = (a, b) => [...Array(a).fill({ type: "a" }), ...Array(b).fill({ type: "new" })]
  assert.deepEqual(forecast(calls(4, 6), found), [2, 10]); assert.deepEqual(forecast(calls(1, 0), found), [0, 1])
})

// The page's own script for the visitor's file, with a small stand-in for the browser: drop a file, type a number, change a choice, read what is shown
function visitor() {
  const nodes = {}, saved = [], made = () => ({ kids: [], style: { setProperty() {} }, append(...kids) { this.kids.push(...kids) }, replaceChildren(...kids) { this.kids = kids }, replaceWith() {}, addEventListener() {}, click() { saved.push([this.download, this.href]) }, get parentNode() { return this.up ??= made() } })
  const $ = id => nodes[id] ??= made(), lines = readFileSync(new URL("../page/template.html", import.meta.url), "utf8").split("<script>")[1], start = ["const D =", "const el =", "const calm ="].map(s => lines.split("\n").find(l => l.startsWith(s))).join("\n")
  new Function("document", "matchMedia", "URL", "Blob", "setTimeout", start + "\n" + source + lines.split("/*OWN*/")[1].split("// The survey room")[0])({ getElementById: $, createElement: made }, () => ({ matches: false }), { createObjectURL: text => text }, function ([text]) { return Object(text) }, () => {})
  return {
    $, read: id => $(id).textContent, save: () => { $("callsFile").onclick(); return saved.at(-1).map(String) },
    type: n => { $("callsN").value = String(n); $("callsN").oninput(); $("callsN").onchange() },
    drop: async text => { $("file").onchange({ target: { files: [{ size: 1, name: "a.csv", arrayBuffer: async () => new TextEncoder().encode(text) }] } }); await new Promise(setImmediate) },
  }
}
test("the page opens the sample on 600 calls, and saves the calls that it shows", () => {
  const { $, read, type, save } = visitor(), { file, list, found } = opened(sampleCsv()), numbers = () => [$("callsN").value, read("saidN"), read("quietN"), read("saidText")]; $("sample").onclick()
  assert.deepEqual(numbers(), [600, "478", "122", "said “not fixed”, worst types first"]); assert.deepEqual([$("pick").open, $("ownCalls").hidden], [false, false])
  assert.deepEqual(save(), ["call-list-600.csv", callFile(file, list.slice(0, 600))])
  type(100); assert.deepEqual(numbers(), [100, "100", "0", "of the 478 who said “not fixed”, worst types first"]); assert.deepEqual(save(), ["call-list-100.csv", callFile(file, list.slice(0, 100))])
  assert.match(read("ownWhy"), /Customers who did not answer may differ from those who did\.$/); assert.match(read("ownOrder"), /^Worst types first\. A type with few answers is placed closer to the average\./)
  assert.ok(read("ownBoth").startsWith(`Of 100 requests with an answer, ${Math.round(100 * found.all.both / found.all.seen)} were closed on time and are still not fixed`)); assert.ok(found.all.both < found.all.open)
  type(2.6); assert.equal($("callsN").value, 3); const [onTime] = $("choices").kids[1].kids[0].kids; onTime.value = "-1"; onTime.onchange(); assert.deepEqual([$("callsN").value, read("ownBoth")], [3, ""]) // the corrected number stays when a choice changes
})
test("the page says how it reads a score, and what the calls shown answered", async () => {
  const { $, read, type, drop } = visitor(), bad = [["Battery", 5], ["Screen", 1]].flatMap(([kind, n]) => Array.from({ length: 200 }, (_, i) => `${kind},${i % 8 < n ? 1 + i % 2 : 4 + i % 2}`)); await drop("type,csat score\n" + bad.join("\n") + "\nBattery,".repeat(300))
  assert.equal($("readAs").kids[0], "Read as: type = type, answer = csat score (4, 5 = fixed) "); assert.equal($("pick").open, false)
  type(50); assert.deepEqual([read("saidText"), read("saidHas"), read("quietHas")], ["of the 150 who said “not fixed”, worst scores (“1”) first", "all answered “1”", ""])
  type(200); assert.deepEqual([read("saidN"), read("saidHas"), read("quietN"), read("quietHas")], ["150", "100 answered “1”, 50 answered “2”", "50", "all empty"])
})
test("the column choices open by themselves when the page needs one", async () => {
  const { $, drop } = visitor(), seen = async text => { await drop(text); return [$("pick").open, $("ownCalls").hidden] }
  assert.deepEqual(await seen("type,customer effort score\n" + ["a,1", "a,2", "b,4", "b,5"].join("\n")), [true, true])
  assert.deepEqual(await seen("type,fixed\n" + answered(["a", 20, 20]).join("\n")), [true, false]) // one type: another column is needed
  assert.deepEqual(await seen("type,fixed\n" + answered(["a", 20, 20], ["b", 2, 38]).join("\n")), [false, false])
})
