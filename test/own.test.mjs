import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"
import { forecast } from "../explore/forecast_calls.mjs"

const source = readFileSync(new URL("../page/own.js", import.meta.url), "utf8")
const names = "flipOrder, decode, readCsv, guessYes, guessNeither, readGroups, guessColumns, countFile, hundredSquares, callList, callFile, holds, typesDiffer, timesRandom, testedOn, madeOf, likely, asBad, random, shuffle, sampleCsv"
const { flipOrder, decode, readCsv, guessYes, guessNeither, readGroups, guessColumns, countFile, hundredSquares, callList, callFile, holds, typesDiffer, timesRandom, testedOn, madeOf, likely, asBad, random, shuffle, sampleCsv } = new Function(`${source}; return { ${names} }`)()
// Reads a file as the page does before the visitor touches anything
function opened(text) {
  const file = readCsv(text), g = guessColumns(file), values = c => [...new Set(file.rows.map(r => r[c]).filter(Boolean))]
  const pick = { ...g, timeYes: new Set(guessYes(values(g.time), file.head[g.time], false)), fixedYes: new Set(guessYes(values(g.fixed), file.head[g.fixed])), fixedNone: new Set(guessNeither(values(g.fixed), file.head[g.fixed])), head: file.head[g.fixed] }, found = countFile(file.rows, pick)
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
test("an NPS title gives the NPS groups, and only on whole scores from 0 to 10", () => {
  const all = Array.from({ length: 11 }, (_, i) => String(i)), groups = (head, values = all) => { const pick = { fixedYes: new Set(guessYes(values, head)), fixedNone: new Set(guessNeither(values, head)) }; return readGroups(values, pick) }
  for (const head of ["NPS score", "nps_2", "Net Promoter", "Would you recommend us?", "Recommanderiez-vous ce service ?"]) assert.equal(groups(head), "9, 10 = fixed; 7, 8 = no clear answer; 0 to 6 = not fixed", head)
  assert.equal(groups("score"), "6 to 10 = fixed; 5 = no clear answer; 0 to 4 = not fixed"); assert.equal(groups("NPS", ["1", "2", "3", "4", "5"]), "4, 5 = fixed; 3 = no clear answer; 1, 2 = not fixed")
  assert.deepEqual(guessYes(all, "NPS"), ["9", "10"]); for (const code of ["99", "11.5", "-1", "10 - Yes"]) assert.deepEqual(guessYes([...all, code], "NPS"), [], code); assert.deepEqual(guessYes([...all, "6.5"], "NPS"), ["6", "7", "8", "9", "10", "6.5"])
  assert.equal(groups("NPS", ["0", "6", "7", "10", "Not rated"]), "10 = fixed; 7, “Not rated” = no clear answer; 0, 6 = not fixed"); assert.equal(groups("NPS (1 = best)"), "") // the visitor chooses
  const { file, list } = opened("type,NPS score\n" + ["a,6", "a,0", "a,3", "a,8", "a,10"].join("\n")); assert.deepEqual(list.filter(l => !l.silent).map(l => file.rows[l.line][1]), ["0", "3", "6"]) // nobody gave a 9
  assert.match(readFileSync(new URL("../PROTOCOL.md", import.meta.url), "utf8"), /9 and 10 count as "fixed", 7 and 8 as no clear answer, 0 to 6 as "not fixed"/)
})
test("says how the answers are read, unless they are a plain yes or no", () => {
  const read = (yes, none, ...values) => readGroups(values, { fixedYes: new Set(yes), fixedNone: new Set(none) })
  for (const plain of [["Yes", "No"], ["oui", "non", "Oui"], ["Fixed", "Not fixed"]]) assert.equal(read([plain[0], plain[2]], [], ...plain), "")
  assert.equal(read(["No"], [], "Yes", "No"), "“No” = fixed; “Yes” = not fixed"); assert.equal(read(["1"], [], "0", "1"), "1 = fixed; 0 = not fixed"); assert.equal(read([], [], "1", "2"), "") // nothing chosen yet
  assert.equal(read(["Satisfied"], ["Neutral"], "Dissatisfied", "Neutral", "Satisfied", "Very dissatisfied"), "“Satisfied” = fixed; “Neutral” = no clear answer; “Very dissatisfied”, “Dissatisfied” = not fixed")
  assert.equal(read(["Yes"], [], "Yes", "No, not yet", "Partly"), "“Yes” = fixed; “No, not yet”, “Partly” = not fixed") // an answer may hold a comma
  assert.equal(read(["4"], [], "1", "2", "3", "4", "5", "6"), "4 = fixed; 1, 2, 3, 5, 6 = not fixed") // no range over a hole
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
  assert.deepEqual([found.all.n, found.all.open], [2, 1]); assert.deepEqual([said, quiet], [[1], [2, 3, 4]])
})
test("reads the first line that Excel adds", () => { assert.deepEqual(readCsv("sep=;\r\na;b\r\n1;2").head, ["a", "b"]) })
test("counts by type, leaves out empty cells, and ranks rare types carefully", () => {
  const rows = [...Array(100).fill("a,yes,no"), ...Array(100).fill("b,no,yes"), "c,yes,no", "d,,yes", ",yes,yes"]
  const r = guessed("type,on time,fixed\n" + rows.join("\n"))
  assert.deepEqual([r.all.n, r.seen.length, r.seen.filter(s => s === "10").length], [202, 201, 101])
  assert.deepEqual(r.kinds.map(k => k.name), ["a", "c", "d", "b"]); assert.equal(r.kinds[1].few, true)
})
test("a half-empty on-time column never changes the ranking, and only the lines that say it are counted as on time", () => {
  const lines = Array.from({ length: 200 }, (_, i) => ["a", i < 10 ? "yes" : "", i % 5 ? "no" : "yes"]).concat(Array.from({ length: 200 }, (_, i) => ["b", "", i % 5 ? "yes" : "no"]))
  const { all, kinds, seen } = guessed("type,on time,fixed\n" + lines.map(l => l.join(",")).join("\n")), without = guessed("type,fixed\n" + lines.map(l => l[0] + "," + l[2]).join("\n"))
  assert.deepEqual(kinds, without.kinds); assert.deepEqual([all.n, seen.length, seen.filter(s => s === "10").length, new Set(without.seen)], [400, 10, 8, new Set(["01", "00"])])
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
test("the worst words come first, and \"not completely\" or \"not very\" is a mild answer, in English and in French", () => {
  const order = (yes, ...worstFirst) => {
    const mixed = Array.from({ length: 5 * worstFirst.length }, (_, i) => worstFirst[i * 7 % worstFirst.length]).reverse(), { file, pick, list } = opened("type,satisfied?\n" + [yes, ...mixed].map(v => `a,"${v}"`).join("\n"))
    assert.deepEqual(list.map(l => file.rows[l.line][pick.fixed]), worstFirst.flatMap(v => Array(5).fill(v)))
  }
  order("Satisfied", "Very dissatisfied", "Dissatisfied", "Somewhat dissatisfied"); order("Yes", "Not at all", "No", "Partly"); order("Fixed", "Not fixed", "Not completely fixed")
  order("Satisfied", "Extremely dissatisfied", "Not satisfied", "Not very satisfied"); order("Satisfied", "Not satisfied at all", "No", "Slightly dissatisfied"); order("Yes", "Not fixed, very bad", "No", "It isn’t fully fixed")
  order("Oui", "Pas du tout", "Non", "Pas complètement"); order("Oui", "Très insatisfait", "Insatisfait", "Plutôt insatisfait"); order("Oui", "Non", "Partiellement")
  order("Satisfied", "Strongly dissatisfied", "Dissatisfied", "Mostly dissatisfied"); order("Fixed", "Not fixed", "Not entirely fixed"); order("Fixed", "Not fixed", "Almost fixed"); order("Yes, completely", "No", "Partly")
  assert.deepEqual(guessYes(["Extremely satisfied", "Satisfied", "Not very satisfied"]), ["Extremely satisfied", "Satisfied"]) // or the happiest customers would be called first
})
test("a happy answer that is not one of the usual words is never read as \"not fixed\" without asking, and it is called last", () => {
  for (const asked of [["Extremely satisfied", "Somewhat satisfied", "Neither satisfied nor dissatisfied", "Somewhat dissatisfied", "Extremely dissatisfied"], ["Satisfied", "Extremely satisfied with everything", "Dissatisfied"], ["Satisfied", "Very satisfied!", "Dissatisfied"],
    ["Very satisfied", "Fairly satisfied", "Not very satisfied", "Not at all satisfied"], ["Yes", "Yes, partly", "No"],
    ["Very happy", "Happy", "OK", "Unhappy", "Very unhappy"], ["Excellent", "OK", "Poor"], ["Very good", "Good", "OK", "Poor", "Very poor"], ["Great", "OK", "Bad"]]) assert.deepEqual(guessYes(asked), [], asked.join())
  for (const [fixed, ...rest] of [["Yes, completely", "No", "Partly"], ["Oui, tout à fait", "Non"], ["OK", "Not OK", "Not good", "Unhappy"], ["Satisfied", "Dissatisfied", "Not satisfied", "Isn’t satisfied", "No longer satisfied", "Pas satisfait", "Neither satisfied nor dissatisfied"]]) assert.deepEqual(guessYes([fixed, ...rest]), [fixed])
  const order = (fixed, ...worstFirst) => { // after the visitor's choice
    const rows = [...Array(5).fill(worstFirst).flat(), fixed].map(v => ["a", v]), pick = { type: 0, time: -1, fixed: 1, fixedYes: new Set([fixed]), fixedNone: new Set() }; assert.deepEqual(callList(rows, pick, countFile(rows, pick)).map(l => rows[l.line][1]), worstFirst.flatMap(v => Array(5).fill(v))) }
  order("Very satisfied", "Not at all satisfied", "Not very satisfied", "Fairly satisfied"); order("Very satisfied", "Very dissatisfied", "Fairly dissatisfied", "Fairly satisfied"); order("Très satisfait", "Pas du tout satisfait", "Peu satisfait", "Assez satisfait")
  order("Extremely satisfied", "Extremely dissatisfied", "Moderately dissatisfied", "Slightly dissatisfied", "Slightly satisfied", "Moderately satisfied"); order("Yes", "No", "Partly", "Yes, partly", "Yes, it is", "Yes, completely!")
  order("Very happy", "Very unhappy", "Unhappy", "OK"); order("Very good", "Very poor", "Poor", "Good")
})
test("when \"no\" is the good answer, as in \"Still not fixed?\", a plain yes is called before a partly", () => {
  const order = (title, good, ...worstFirst) => {
    const file = readCsv(`type,${title}\n` + [...Array(5).fill([...worstFirst].reverse()).flat(), good].map(v => `a,"${v}"`).join("\n")), pick = { ...guessColumns(file), fixedYes: new Set([good]), fixedNone: new Set() }
    assert.deepEqual(guessYes([good, ...worstFirst], title), []) // the page asks, the visitor chose
    assert.deepEqual(callList(file.rows, pick, countFile(file.rows, pick)).map(l => file.rows[l.line][1]), worstFirst.flatMap(v => Array(5).fill(v))) }
  order("Still not fixed?", "No", "Yes", "Partly"); order("Problem not solved?", "No, it is solved", "Yes, completely", "Yes", "Yes, partly"); order("Still unresolved?", "Not at all", "Yes", "Partly")
  order("Problème non résolu ?", "Non", "Oui", "En partie"); order("Problème non réglé ?", "Pas du tout", "Oui", "En partie")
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
  assert.deepEqual([text(said), text(quiet), text([4, 5]), text([1, 2])], ["2 answered “2”, 1 “1”", "3 empty, 1 answered “3”, 1 “n/a”", "all empty", "all answered “2”"])
  assert.equal(text([0, 1, 2, 3, 4, 5, 6, 7]), "3 empty, 2 answered “2”, 1 “1”, 2 other")
})
test("the line under the calls goes from the worst answer to the mildest, and only the mildest go into other", () => {
  const line = (head, ...counts) => { const { file, pick, list } = opened(`type,${head}\n` + counts.flatMap(([answer, n]) => Array(n).fill("a," + answer)).join("\n")); return holds(file.rows, list.filter(l => !l.silent), pick.fixed) }
  assert.equal(line("csat score", [5, 9], [4, 9], [3, 9], [2, 7], [1, 2]), "2 answered “1”, 7 “2”")
  assert.equal(line("NPS score", [10, 9], [6, 8], [5, 7], [4, 6], [2, 5], [0, 1]), "1 answered “0”, 5 “2”, 6 “4”, 15 other")
  assert.equal(line("satisfied?", ["Satisfied", 9], ["Somewhat dissatisfied", 9], ["Dissatisfied", 5], ["Very dissatisfied", 2]), "2 answered “Very dissatisfied”, 5 “Dissatisfied”, 9 “Somewhat dissatisfied”")
})
test("100 squares: fixed first, as many as the shares say, and the number of requests on time and not fixed is exact", () => {
  const counts = squares => ["01", "11", "10", "00"].map(key => squares.filter(s => s === key).length), lines = (...n) => ["01", "11", "10", "00"].flatMap((key, i) => Array(n[i]).fill(key))
  const { seen } = guessed(sampleCsv()), squares = hundredSquares(seen); assert.deepEqual(counts(squares), counts(seen).map(n => Math.round(100 * n / seen.length))); assert.deepEqual(squares, lines(...counts(squares)))
  const dice = random(3); for (let i = 0; i < 2000; i++) {
    const n = Array.from({ length: 4 }, () => Math.floor(dice() ** 3 * 40)), all = n.reduce((a, b) => a + b); if (!all) continue
    const mine = counts(hundredSquares(lines(...n))); assert.equal(mine.reduce((a, b) => a + b), 100)
    assert.equal(mine[2], Math.round(100 * n[2] / all)); assert.equal(mine[2] + mine[3], Math.round(100 * (n[2] + n[3]) / all)); mine.forEach((m, k) => assert.ok(m >= 0 && Math.abs(m - 100 * n[k] / all) <= 1.01, `${n} gives ${mine}`))
  }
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
  const kinds = n => [{ n, open: .8 * n }, { n, open: .4 * n }, { n: 2 * n, open: .2 * n }], flat = [{ n: 500, open: 150 }, { n: 500, open: 150 }], told = (found, here = " (here 380)") => `For those with no clear answer: tested on half of your own answers, worst types first ${found} random calls, when calling one in ten${here}.`
  assert.equal(testedOn(kinds(300), 3800), told("found about 2.3 times as many “not fixed” as"))
  assert.equal(testedOn(kinds(100), 3800), told("found more “not fixed” than")); assert.match(testedOn(kinds(40), 3800), /cannot be tested/)
  assert.equal(testedOn(flat, 3800), told("did no better than")); assert.equal(testedOn(kinds(100), 3), told("found more “not fixed” than", ""))
})
test("the test of the list never uses the answers it hides: with answers at random, it finds no gain", () => {
  const dice = random(5); let total = 0
  for (let i = 0; i < 200; i++) total += timesRandom(countFile(Array.from({ length: 200 }, () => ["type " + Math.floor(dice() * 60), dice() < .3 ? "no" : "yes"]), { type: 0, time: -1, fixed: 1, fixedYes: new Set(["yes"]), fixedNone: new Set() }).kinds, .1)
  assert.ok(Math.abs(total / 200 - 1) < .05, `${total / 200} times, for 1`)
})
test("says what the first calls are made of, and blames the process only when no other type may be as bad", () => {
  const calls = (...list) => list.flatMap(([type, n]) => Array(n).fill({ type })), kinds = (...list) => list.map(([name, n, open]) => ({ name, n, open, few: n < 30 }))
  const apart = kinds(["a", 200, 160], ["b", 200, 80], ["c", 10, 8]), equal = kinds(["a", 200, 90], ["b", 200, 85], ["c", 200, 80], ["d", 200, 79], ["e", 200, 10])
  assert.equal(madeOf(calls(["a", 100]), apart), "All 100 are “a”: look at the process, not only at the calls.")
  assert.equal(madeOf(calls(["a", 100]), equal), "All 100 are “a”, but “b” and 2 others may be as bad."); assert.equal(madeOf(calls(["a", 9]), equal.slice(0, 2)), "All 9 are “a”, but “b” may be as bad.")
  assert.equal(madeOf(calls(["c", 100]), kinds(["c", 20, 20], ["b", 200, 40])), "All 100 are “c”.") // 20 answers are too few to blame a process
  assert.equal(madeOf(calls(["c", 100]), kinds(["c", 20, 10], ["b", 200, 80], ["d", 9, 4])), "All 100 are “c”, but “b” may be as bad.")
  assert.equal(madeOf(calls(["a", 1200], ["b", 1]), apart), "In this order: 1,200 “a”, then 1 “b”."); assert.equal(madeOf(calls(["a", 1]), apart), "It is “a”.")
  assert.equal(madeOf(calls(["a", 1], ["b", 1], ["c", 1], ["d", 1]), equal), "In this order: 1 “a”, then 1 “b”, then 1 “c”, then 1 other type.")
  assert.equal(madeOf(calls(["a", 40], ["new", 60]), apart), "In this order: 40 “a”, then 60 “new”. No clear answer yet about “new”: placed at the average.")
})
test("a type with few answers may be as bad as the worst one only when its range reaches it", () => {
  const kind = (n, open) => ({ n, open, few: n < 30 }), worst = kind(200, 150)
  assert.deepEqual([kind(22, 15), kind(22, 8), kind(2, 1), kind(200, 149)].map(k => asBad(k, worst)), [true, false, true, false]); assert.equal(asBad(kind(22, 15), kind(20, 16)), false)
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
  assert.equal(madeOf(silent, found.kinds), "All 122 are “Damaged item”: look at the process, not only at the calls."); assert.deepEqual(found.kinds.filter(k => asBad(k, found.kinds[0])).map(k => k.name), ["Lost gift card"]); assert.match(testedOn(found.kinds, 3800), /about \d\.\d times/)
})
test("the forecast that failed its check counts what its rule says, on an example done by hand", () => {
  // a: 20 answers, all "not fixed", pulled to 0.75. new: no answer, so the average, 0.5. Expected: 4 x 0.75 + 6 x 0.5 = 6
  // variance of a: 4 x 0.1875 + 16 x (0.1875 / 40 + 0.0625) = 1.825; of new: 6 x 0.25 + 36 x 0.25 / 20 = 1.95. 1.645 x the root of 3.775 = 3.196, so 2.804 to 9.196
  const found = { all: { n: 60, open: 30 }, kinds: [{ name: "a", n: 20, open: 20, score: .75 }] }, calls = (a, b) => [...Array(a).fill({ type: "a" }), ...Array(b).fill({ type: "new" })]
  assert.deepEqual(forecast(calls(4, 6), found), [2, 10]); assert.deepEqual(forecast(calls(1, 0), found), [0, 1])
})

// The page's own script for the visitor's file, with a small stand-in for the browser: drop a file, type a number, change a choice, read what is shown
function visitor() {
  const nodes = {}, saved = [], made = () => ({ kids: [], style: { setProperty() {} }, setAttribute(name, value) { this[name] = value }, append(...kids) { this.kids.push(...kids) }, replaceChildren(...kids) { this.kids = kids }, replaceWith() {}, addEventListener() {}, click() { saved.push([this.download, this.href]) }, get parentNode() { return this.up ??= made() } })
  const $ = id => nodes[id] ??= made(), lines = readFileSync(new URL("../page/template.html", import.meta.url), "utf8").split("<script>")[1], start = ["const D =", "const el =", "const calm ="].map(s => lines.split("\n").find(l => l.startsWith(s))).join("\n") + "\n" + lines.match(/function wall[^]*?\n}\n/)[0]
  new Function("document", "matchMedia", "URL", "Blob", "setTimeout", start + "\n" + source + lines.split("/*OWN*/")[1].split("// The survey room")[0])({ getElementById: $, createElement: made }, () => ({ matches: false }), { createObjectURL: text => text }, function ([text]) { return Object(text) }, () => {})
  return {
    $, read: id => $(id).textContent, save: () => { $("callsFile").onclick(); return saved.at(-1).map(String) },
    calls: () => $("tell").kids.flatMap(p => p.kids?.length ? [[p.kids[0].textContent, p.kids[2].textContent, p.kids[2].kids[0].textContent]] : []), bold: () => $("tell").kids.at(-1).textContent,
    squares: () => ["", " open"].flatMap(open => ["", " late"].map(late => $("ownWall").kids.filter(t => t.className === "t" + late + open).length)), // fixed: on time, late; not fixed: on time, late
    type: n => { $("callsN").value = String(n); $("callsN").oninput(); $("callsN").onchange() },
    drop: async text => { $("file").onchange({ target: { files: [{ size: 1, name: "a.csv", arrayBuffer: async () => new TextEncoder().encode(text) }] } }); await new Promise(setImmediate) },
  }
}
test("the page opens the sample on 600 calls, and saves the calls that it shows", () => {
  const { $, read, type, save, calls } = visitor(), { file, list } = opened(sampleCsv()); $("sample").onclick()
  assert.equal($("callsN").value, 600); assert.deepEqual(calls(), [["478", "said “not fixed”, worst types first", "all answered “no”"], ["122", "of 3,800 with no clear answer, worst types first", "all empty"]]); assert.deepEqual([$("pick").open, $("ownCalls").hidden], [false, false])
  assert.deepEqual(save(), ["call-list-600.csv", callFile(file, list.slice(0, 600))]); assert.match(read("ownOrder"), /^Worst types first\. A type with few answers is placed closer to the average\./)
  type(100); assert.deepEqual(calls(), [["100", "of 478 who said “not fixed”, worst types first", "all answered “no”"]]); assert.deepEqual(save(), ["call-list-100.csv", callFile(file, list.slice(0, 100))])
  type(2.6); assert.equal($("callsN").value, 3); const [onTime] = $("choices").kids[1].kids; onTime.value = "-1"; onTime.onchange(); assert.equal($("callsN").value, 3) // the corrected number stays when a choice changes
})
test("the test of the order and the bold line are there only when a call goes to a customer with no clear answer", async () => {
  const { $, read, type, bold, drop } = visitor(), proof = /^For those with no clear answer: .* 1\.9 times .* \(here 380\)\. Customers who did not answer may differ from those who did\.$/; $("sample").onclick()
  assert.match(read("ownWhy"), proof); assert.equal(bold(), "All 122 are “Damaged item”: look at the process, not only at the calls.")
  for (const n of [100, 478]) { type(n); assert.deepEqual([read("ownWhy"), bold()], ["", ""]) }
  type(479); assert.match(read("ownWhy"), proof); assert.equal(bold(), "It is “Damaged item”.")
  await drop("type,fixed\n" + answered(["a", 0, 40], ["b", 0, 40]).join("\n")); assert.match(read("ownWhy"), /nobody to call back/); assert.equal(bold(), "")
  await drop("type,fixed\n" + answered(["a", 14, 0], ["b", 0, 15]).join("\n")); assert.match(read("ownWhy"), /^With 29 answers, the types cannot be compared yet\./); await drop("type,fixed\n" + answered(["a", 8, 8], ["b", 7, 7]).join("\n")); assert.match(read("ownWhy"), /^With 30 answers, chance alone could explain/)
})
test("the page draws the visitor's answers as 100 squares, with the number to remember", async () => {
  const { $, read, squares, drop } = visitor(), few = n => "type,on time,fixed\n" + Array.from({ length: n }, (_, i) => `a,${i % 2 ? "yes" : "no"},${i % 3 ? "yes" : "no"}`).join("\n"); $("sample").onclick()
  assert.deepEqual([read("ownBig"), read("ownBoth"), squares()], [32, "of 100 requests with a clear answer were closed on time and are still not fixed for the customer", [46, 14, 32, 8]])
  assert.equal($("ownWall")["aria-label"], "100 requests: 40 not fixed, 32 of them closed on time")
  const file = name => readFileSync(new URL(name, import.meta.url), "utf8"); assert.ok(file("../README.md").includes(`100 squares: ${read("ownBig")} were closed on time and are not fixed`))
  assert.ok(file("../page/template.html").includes('<i class="key ok"></i>Fixed</span><span><i class="key open"></i>Not fixed</span><span id="ownCorner"><i class="corner"></i>Closed on time</span>')); assert.match(file("../page/template.html"), /@media \(max-width:860px\).*#ownWall, #ownWall \+ \.legend \{ display:none; \}/)
  const says = (value, text) => { const s = $("choices").kids[2].kids.find(l => l.textContent === `“${value}”`).kids[0]; s.selectedIndex = s.kids.findIndex(o => o.textContent === text); s.onchange(); return read("ownBig") } // the values of the "on time" column
  assert.deepEqual([says("yes", "Late"), says("no", "On time")], [40, 8]) // no value means "on time": the share not fixed. Then the two are swapped
  await drop(few(29)); assert.deepEqual([$("own100").hidden, $("ownCalls").hidden], [true, false]); await drop(few(30)); assert.deepEqual([$("own100").hidden, read("ownBig")], [false, 17])
  await drop("type,csat score\n" + Array.from({ length: 100 }, (_, i) => `a,${1 + i % 5}`).join("\n")); assert.deepEqual([read("ownBig"), read("ownBoth"), squares(), $("ownCorner").hidden], [50, "of 100 requests with a clear answer are counted as not fixed", [0, 50, 0, 50], true])
  await drop(few(80).replaceAll("a,no", "a,")); assert.match(read("ownBoth"), /^of 100 requests with a clear answer \(40 with an “on time” value\) were closed/); await drop("nothing"); assert.equal($("ownCalls").hidden, true)
})
test("the page says how it reads a score, and what the calls shown answered", async () => {
  const { $, type, drop, calls, save } = visitor(), bad = [["Battery", 5], ["Screen", 1]].flatMap(([kind, n]) => Array.from({ length: 200 }, (_, i) => `${kind},${i % 8 < n ? 1 + i % 2 : 4 + i % 2}`)); await drop("type,csat score\n" + bad.join("\n") + "\nBattery,".repeat(300))
  assert.equal($("readAs").kids[0], "Read as: type = type, answer = csat score (4, 5 = fixed; 1, 2 = not fixed) "); assert.equal($("pick").open, false)
  type(50); assert.deepEqual(calls(), [["50", "of 150 counted as “not fixed”, worst answers first", "all answered “1”"]]); assert.match(save()[1], /\r\n1,counted as not fixed,/)
  type(200); assert.deepEqual(calls().map(([n, , what]) => [n, what]), [["150", "100 answered “1”, 50 “2”"], ["50", "all empty"]])
  await drop("type,NPS score\n" + Array.from({ length: 110 }, (_, i) => `a,${i % 11}`).join("\n")); assert.equal($("readAs").kids[0], "Read as: type = type, answer = NPS score (9, 10 = fixed; 7, 8 = no clear answer; 0 to 6 = not fixed) "); assert.equal(calls()[0][2], "10 answered “0”, 10 “1”, 10 “2”, 40 other")
})
test("the column choices open by themselves when the page needs one", async () => {
  const { $, drop } = visitor(), seen = async text => { await drop(text); return [$("pick").open, $("ownCalls").hidden] }
  assert.deepEqual(await seen("type,customer effort score\n" + ["a,1", "a,2", "b,4", "b,5"].join("\n")), [true, true])
  assert.deepEqual(await seen("type,fixed\n" + answered(["a", 20, 20]).join("\n")), [true, false]) // one type: another column is needed
  assert.deepEqual(await seen("type,fixed\n" + answered(["a", 20, 20], ["b", 2, 38]).join("\n")), [false, false])
})
