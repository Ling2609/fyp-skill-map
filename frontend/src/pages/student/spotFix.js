// Small rewrites of a plan's Markdown before it is drawn, on screen and in the PDF.
//
//  0. endTableAtProse — a note written straight under a table (no blank line) would become a one-cell table row and
//     widen the first column; a blank line ends the table first.
//  1. normaliseFinishRow — the row "| Add it to SkillMap | Add the project … |" becomes a normal row: the words move
//     into the action cell and the number slot is left empty, so every row of the step table has the same shape.
//  2. splitSpotFix — in "Common mistakes", "Spot" and "Fix" get their own lines. The assistant has written three
//     shapes over time (one paragraph, italic labels on their own lines, nested sub-bullets); this turns the first two
//     into the third, so a saved conversation reads like a plan generated today.
const SPOT = /[*_]*\bspot(?:\s+it)?\s*:[*_]*\s*/i
const FIX = /[*_]*\bfix\s*:[*_]*\s*/i
const ITEM = /^(\s*)(\d+\.|[-*+])\s+/
const FINISH_ROW = /^\|\s*add it to skillmap\s*\|\s*(.*?)\s*\|(.*)$/i

const tidy = (text) => text.replace(/^[\s.;,–-]+|[\s.;,–-]+$/g, '')

export function endTableAtProse(markdown) {
  const out = []
  let inTable = false
  for (const line of String(markdown ?? '').split('\n')) {
    const text = line.trim()
    if (inTable && text && !text.includes('|')) out.push('')
    inTable = text.startsWith('|') || (inTable && text.includes('|'))
    out.push(line)
  }
  return out.join('\n')
}

export function normaliseFinishRow(markdown) {
  return String(markdown ?? '').split('\n').map((line) => {
    const found = FINISH_ROW.exec(line.trim())
    if (!found) return line
    return `|  | Add it to SkillMap: ${found[1]} |${found[2]}`
  }).join('\n')
}

export function splitSpotFix(markdown) {
  const lines = String(markdown ?? '').split('\n')
  const out = []
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    const marker = ITEM.exec(line)
    if (!marker) { out.push(line); i += 1; continue }

    // an item runs until the next item or a blank line
    const block = [line]
    let j = i + 1
    while (j < lines.length && lines[j].trim() && !ITEM.test(lines[j])) { block.push(lines[j]); j += 1 }

    const joined = block.map(part => part.trim()).join(' ')
    const spot = SPOT.exec(joined)
    if (!spot) { out.push(...block); i = j; continue }

    const head = tidy(joined.slice(marker[0].length, spot.index))
    const rest = joined.slice(spot.index + spot[0].length)
    const fix = FIX.exec(rest)
    const spotText = tidy(fix ? rest.slice(0, fix.index) : rest)
    const fixText = fix ? tidy(rest.slice(fix.index + fix[0].length)) : ''

    const indent = marker[1]
    out.push(`${indent}${marker[2]} ${head}`)
    if (spotText) out.push(`${indent}   - **Spot it:** ${spotText}${/[.!?]$/.test(spotText) ? '' : '.'}`)
    if (fixText) out.push(`${indent}   - **Fix:** ${fixText}${/[.!?]$/.test(fixText) ? '' : '.'}`)
    i = j
  }
  return out.join('\n')
}

export default splitSpotFix
