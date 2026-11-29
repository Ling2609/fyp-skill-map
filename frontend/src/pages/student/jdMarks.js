// Which words of a job ad to highlight for the skills the skill gap counts (29 Nov, her review: "some counted skills
// aren't highlighted in the ad; either-or ones neither"). Measured on 40 live ads: 81 of 340 counted skills (24%) had no
// highlight, because the ad words a skill differently from its name ("Beam" for Apache Beam, "MFA" for Multi-factor
// authentication, "design, deployment and support of network solutions" for Network deployment).
//
// Every skill carries the ad's own words it was read from (ad_quote), so for each skill, in order:
//   1. its name anywhere in the ad, and each part of an either-or name ("CCNA or CCNP", "React/Vue"), and a shortened
//      name ("Apache Beam" -> "Beam", "Node.js" -> "Node"), whole words only
//   2. else, inside its own quote only: the words that share a stem with the name's words ("deployment", "network"),
//      or its initials ("MFA"); joined into one mark when they sit close together
//   3. else the quote itself, when it is short, so the place the skill was counted from is still shown
//   4. else (the ad was tidied and reworded, so the quote isn't in it): all of the name's key words, by stem, within a
//      few words of each other in one sentence ("Database management" -> "...relational databases such as...")
// Step 2 and 3 never mark text outside the skill's own quote, so a common word ("network") is not marked all over.

const STOP = new Set(['and', 'or', 'of', 'the', 'to', 'in', 'for', 'with', 'on', 'a', 'an', 'skills', 'skill', 'basic', 'basics',
  'knowledge', 'experience', 'management', 'using', 'use'])
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
// the assistant and the ads use no-break and narrow spaces (U+00A0, U+2007, U+202F) and a no-break hyphen (U+2011)
const ODD_SPACE = new RegExp('[' + String.fromCharCode(0xa0, 0x2007, 0x202f) + ']', 'g')
const ODD_HYPHEN = new RegExp(String.fromCharCode(0x2011), 'g')
export const norm = (s) => (s || '').replace(ODD_SPACE, ' ').replace(ODD_HYPHEN, '-')
const stem = (w) => w.toLowerCase().replace(/[^a-z0-9+#]/g, '').replace(/s$/, '').slice(0, 5)
const words = (s) => (s.match(/[A-Za-z0-9+#.]+/g) || []).map(w => w.replace(/\.+$/, '')).filter(Boolean)

// the names to search for anywhere: the name, its either-or parts, a bracketed short form, the name without a vendor
export function variants(name) {
  const n = norm(name).trim()
  const out = new Set([n])
  for (const part of n.split(/\s+or\s+|\s*\/\s*|\s*,\s*/i)) if (part.trim().length > 1) out.add(part.trim())
  const paren = n.match(/^(.*?)\s*\(([^)]+)\)\s*$/)
  if (paren) { out.add(paren[1].trim()); out.add(paren[2].trim()) }
  const w = n.split(/\s+/)
  if (w.length === 2 && /^(apache|google|microsoft|amazon|aws|azure|oracle|adobe|cisco|ibm|sap)$/i.test(w[0])) out.add(w[1])
  if (/\.js$/i.test(n)) out.add(n.replace(/\.js$/i, ''))
  return [...out].filter(v => v.length > 1)
}

function findAll(text, term) {
  const re = new RegExp(`(?<![\\w-])${esc(term)}(?![\\w-])`, 'gi')
  const found = []
  for (let m; (m = re.exec(text));) found.push([m.index, m.index + m[0].length])
  return found
}

// where the skill's quote sits in this text (the longest piece, when the quote has "..." in it)
function locateQuote(text, quote) {
  const pieces = norm(quote).split(/\s*(?:\.\.\.|…)\s*/).map(p => p.trim()).filter(p => p.length > 3).sort((a, b) => b.length - a.length)
  const low = text.toLowerCase()
  for (const p of pieces) {
    const at = low.indexOf(p.toLowerCase())
    if (at >= 0) return [at, at + p.length]
  }
  return null
}

// inside [qs, qe): the words sharing a stem with the name's words, or the name's initials
function insideQuote(text, [qs, qe], name) {
  const want = new Set(words(norm(name)).filter(w => !STOP.has(w.toLowerCase()) && w.length > 2).map(stem))
  const initials = words(norm(name)).filter(w => !STOP.has(w.toLowerCase())).map(w => w[0]).join('').toUpperCase()
  const hits = []
  const re = /[A-Za-z0-9+#.]+/g
  const seg = text.slice(qs, qe)
  for (let m; (m = re.exec(seg));) {
    const w = m[0].replace(/\.+$/, '')
    if (!w) continue
    if (want.has(stem(w)) || (initials.length > 1 && w === initials)) hits.push([qs + m.index, qs + m.index + w.length])
  }
  if (!hits.length) return []
  // close together (one short phrase): one mark from the first to the last; else each word on its own
  const span = [hits[0][0], hits[hits.length - 1][1]]
  return span[1] - span[0] <= 32 ? [span] : hits
}

// step 4: every key word of the name (by stem) inside a window of 4 words; the window from first to last is marked
function nearby(text, name) {
  const keys = words(norm(name)).filter(w => !STOP.has(w.toLowerCase()) && w.length > 2)
  const want = [...new Set(keys.map(stem))]
  if (!want.length) return []
  // one key word alone ("IT operations" -> "operations"): only that exact word (or its plural), never "operational"
  const single = want.length === 1 ? keys[0].toLowerCase().replace(/s$/, '') : null
  const toks = [...text.matchAll(/[A-Za-z0-9+#]+/g)].map(m => ({ s: m.index, e: m.index + m[0].length,
    k: single ? (m[0].toLowerCase().replace(/s$/, '') === single ? want[0] : '') : stem(m[0]) }))
  for (let i = 0; i < toks.length; i++) {
    if (!want.includes(toks[i].k)) continue
    const win = toks.slice(i, i + 4)
    const got = new Set(win.filter(t => want.includes(t.k)).map(t => t.k))
    if (got.size === want.length) {
      const last = win.filter(t => want.includes(t.k)).pop()
      if (last.e - toks[i].s <= 34) return [[toks[i].s, last.e]]
    }
  }
  return []
}

// [start, end, kind] ranges to mark in `text` for the skills; kind 'h' = has it, 'm' = missing
// `whole` = the whole ad (all its paragraphs): which names to use is decided once for the ad, so a paragraph without
// "TCP/IP" doesn't fall back to marking "IP"
export function markRanges(text, skills, whole = text) {
  const t = norm(text), all = norm(whole)
  const ranges = []
  for (const { name, quote, kind } of skills) {
    if (!name) continue
    // the full name first; its parts and short forms only when the full name isn't anywhere in the ad
    const full = norm(name).trim()
    const parts = variants(name).slice(1).filter(v => v.length > 2 || /^[A-Z0-9#+]+$/.test(v))
    const terms = findAll(all, full).length ? [full] : parts.filter(v => findAll(all, v).length)
    let found = terms.flatMap(v => findAll(t, v))
    if (!found.length && !terms.length && quote) {
      const q = locateQuote(t, quote)
      if (q) {
        found = insideQuote(t, q, name)
        if (!found.length && q[1] - q[0] <= 48) found = [q]
      }
    }
    if (!found.length && !terms.length) found = nearby(t, name)
    for (const [s, e] of found) ranges.push([s, e, kind])
  }
  // longest first, then drop anything overlapping a kept range
  ranges.sort((a, b) => (b[1] - b[0]) - (a[1] - a[0]))
  const kept = []
  for (const r of ranges) if (!kept.some(k => r[0] < k[1] && k[0] < r[1])) kept.push(r)
  return kept.sort((a, b) => a[0] - b[0])
}
