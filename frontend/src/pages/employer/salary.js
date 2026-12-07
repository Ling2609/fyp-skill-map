// Salary is free text ("RM 3500 - 4500", "4k", "RM 4,000 + bonus"). While the employer types, every whole number
// gets its thousands commas, added and removed as the number grows or shrinks: 900 -> 9,000 -> 90,000 -> 9,000.
// Decimals after a point are left alone; words and "4k" are left as typed.

const NUMBER = /\d(?:[\d,]*\d)?/g // digits, maybe with commas between them

function group(digits) {
  return digits.replace(/\B(?=(\d{3})+$)/g, ',')
}

// Returns the formatted text and where the cursor should be, so typing in the middle keeps the cursor
// beside the same digit.
export function formatSalary(text, caret = text.length) {
  let out = ''
  let last = 0
  let newCaret = null
  for (const m of text.matchAll(NUMBER)) {
    const start = m.index
    const end = start + m[0].length
    const afterPoint = start > 0 && text[start - 1] === '.'
    const formatted = afterPoint ? m[0] : group(m[0].replace(/,/g, ''))
    out += text.slice(last, start)
    if (newCaret === null && caret <= end) {
      if (caret < start) newCaret = out.length - (start - caret)
      else {
        // digits before the cursor inside this number stay before it
        const digitsBefore = text.slice(start, caret).replace(/,/g, '').length
        let i = 0
        let seen = 0
        while (seen < digitsBefore && i < formatted.length) { if (formatted[i] !== ',') seen++; i++ }
        newCaret = out.length + i
      }
    }
    out += formatted
    last = end
  }
  if (newCaret === null) newCaret = out.length + (caret - last)
  out += text.slice(last)
  return { text: out, caret: Math.max(0, Math.min(newCaret, out.length + 0)) }
}

// Backspace or Delete on a comma would do nothing (the comma comes straight back), so remove the digit
// next to it instead, as banking apps do.
export function salaryInput(prev, next, caret) {
  if (prev.length - next.length === 1 && prev.slice(0, caret) + prev.slice(caret + 1) === next && prev[caret] === ',') {
    const backspace = caret > 0 && next.length >= caret
    if (backspace && /\d/.test(next[caret - 1] || '')) return formatSalary(next.slice(0, caret - 1) + next.slice(caret), caret - 1)
  }
  return formatSalary(next, caret)
}
