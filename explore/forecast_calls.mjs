// The forecast that failed its check, and is not on the page: how many of these calls should end with "not fixed", 9 times in 10, if these customers are like those who answered.
// The rule and the result are in PROTOCOL.md. calls: one { type } per call. all, kinds: what countFile() in page/own.js gives
const PULL = 20

export function forecast(calls, { all, kinds }) {
  const perType = new Map(); let expected = 0, spread = 0
  for (const { type } of calls) perType.set(type, (perType.get(type) ?? 0) + 1)
  for (const [type, m] of perType) {
    const { n, open, score: s } = kinds.find(k => k.name === type) ?? { n: 0, open: 0, score: all.open / all.n }
    expected += m * s
    spread += m * s * (1 - s) + m * m * (s * (1 - s) / (n + PULL) + (n ? open / n - s : 0) ** 2)
  }
  const side = 1.645 * Math.sqrt(spread)
  return [Math.max(0, Math.floor(expected - side)), Math.min(calls.length, Math.ceil(expected + side))]
}
