// Used by both pages. src/page.py copies this file into them
const D = /*DATA*/null, $ = id => document.getElementById(id), pct = v => Math.round(v) + "%", days = n => n === 1 ? "1 day" : n + " days"
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e }
const svg = (tag, at, text) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in at) e.setAttribute(k, at[k]); if (text != null) e.textContent = text; return e }
const calm = matchMedia("(prefers-reduced-motion:reduce)"), slim = matchMedia("(max-width:860px)")
const focusOn = node => node.focus({ preventScroll: true }), glide = (node, block = "start") => node.scrollIntoView({ block, behavior: calm.matches ? "auto" : "smooth" })
const numbers = (id, list) => $(id).append(...list.map(([n, t]) => { const d = el("div"); d.append(el("b", n), el("span", t)); return d }))
