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
  // 8 Dec (exploratory testing P3): a comma left in front of a number ("RM ,000" after the 9 of "RM 9,000" was
  // deleted) is dropped; a comma between two digits, or after a number ("RM 4,000, bonus"), stays
  let cleaned = ''
  for (let i = 0; i < text.length; i++) {
    if (text[i] === ',' && /\d/.test(text[i + 1] || '') && !/\d/.test(text[i - 1] || '')) {
      if (i < caret) caret--
      continue
    }
    cleaned += text[i]
  }
  text = cleaned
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
// next to it instead, as banking apps do: Backspace the digit before the comma, Delete the digit after it.
// inputType is the browser's InputEvent.inputType (8 Dec, P3: the three values alone can't tell Delete from
// Backspace, so Delete removed the digit before the comma); without it, Backspace is assumed.
export function salaryInput(prev, next, caret, inputType = '') {
  if (prev.length - next.length === 1 && prev.slice(0, caret) + prev.slice(caret + 1) === next && prev[caret] === ',') {
    if (inputType === 'deleteContentForward') {
      if (/\d/.test(next[caret] || '')) return formatSalary(next.slice(0, caret) + next.slice(caret + 1), caret)
    } else if (caret > 0 && /\d/.test(next[caret - 1] || '')) {
      return formatSalary(next.slice(0, caret - 1) + next.slice(caret), caret - 1)
    }
  }
  return formatSalary(next, caret)
}

// A salary range written high to low ("RM 9,000 - 2,000"). Only two numbers joined by "-", "–", "—" or "to" count as
// a range, both in thousands ("5k - 4k") or neither: "RM 5000 (approx USD 1100)" and "4k - 3500" are left as written
// (8 Dec, P3). Plain numbers count as money only from 100 up, so working hours ("RM 3000, 9-6 Mon-Fri") are not a
// range. Same rule as the server's _check_salary (backend/app/routers/employer.py).
const RANGE = /(\d+(?:\.\d+)?)\s*(k\b)?\s*(?:-|–|—|\bto\b)\s*(?:RM\s*)?(\d+(?:\.\d+)?)\s*(k\b)?/gi
export function salaryReversed(text) {
  for (const m of (text || '').replace(/,/g, '').matchAll(RANGE)) {
    const low = Number(m[1]), high = Number(m[3])
    const isMoney = (m[2] && m[4]) || (!m[2] && !m[4] && Math.min(low, high) >= 100)
    if (isMoney && low > high) return true
  }
  return false
}
