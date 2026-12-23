import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"

const source = readFileSync(new URL("../page/own.js", import.meta.url), "utf8")
const { flipOrder, readCsv, guessYes, guessColumns, hundredSquares, countFile, sampleCsv } = new Function(source + "; return { flipOrder, readCsv, guessYes, guessColumns, hundredSquares, countFile, sampleCsv }")()
const guessed = text => { const f = readCsv(text), g = guessColumns(f), yes = c => new Set(guessYes([...new Set(f.rows.map(r => r[c]))])); return countFile(f.rows, { ...g, timeYes: yes(g.time), fixedYes: yes(g.fixed) }) }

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
  assert.deepEqual(readCsv(""), { head: [], rows: [] })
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
test("a score keeps its scale when nobody gave the lowest marks", () => { assert.deepEqual(guessYes(["3", "4", "5"]), ["4", "5"]) })
test("an empty answer is left out, never counted as a no", () => {
  const r = guessed("type,on time,fixed\na,yes,yes\na,yes,no\na,yes,N/A\na,yes,Don't know\na,no,-")
  assert.equal(r.skipped, 3); assert.equal(r.all.notFixed, 50)
})
test("reads the first line that Excel adds", () => { assert.deepEqual(readCsv("sep=;\r\na;b\r\n1;2").head, ["a", "b"]) })
test("counts by type, leaves out empty cells, and ranks rare types carefully", () => {
  const rows = [...Array(100).fill("a,yes,no"), ...Array(100).fill("b,no,yes"), "c,yes,no", "d,,yes", ",yes,yes"]
  const r = guessed("type,on time,fixed\n" + rows.join("\n"))
  assert.equal(r.skipped, 2); assert.equal(r.all.n, 201); assert.equal(r.all.both, 101)
  assert.deepEqual(r.kinds.map(k => k.name), ["a", "c", "b"]); assert.equal(r.kinds[1].few, true)
})
test("a type named like a built-in word is only a name", () => {
  assert.deepEqual(guessed("type,on time,fixed\n__proto__,yes,no\nconstructor,yes,yes").kinds.map(k => k.n), [1, 1])
})
test("the squares always add up to 100", () => {
  for (let time = 0; time <= 23; time++) for (let open = 0; open <= 23; open++) for (let both = Math.max(0, time + open - 23); both <= Math.min(time, open); both++) {
    const s = Object.values(hundredSquares(23, time, open, both)); assert.equal(s.reduce((a, b) => a + b), 100); assert.ok(s.every(v => v >= 0)) }
})
test("the sample is fictional, fixed and readable", () => {
  assert.equal(sampleCsv(), sampleCsv())
  const r = guessed(sampleCsv()); assert.equal(r.all.n, 900); assert.equal(r.skipped, 0); assert.equal(r.kinds.length, 7); assert.equal(r.kinds.filter(k => k.few).length, 1)
})
