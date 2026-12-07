import { describe, expect, it } from 'vitest'
import { formatSalary, salaryInput, salaryReversed } from './salary'

const f = (s) => formatSalary(s).text

describe('formatSalary', () => {
  it('adds and removes commas as the number grows or shrinks', () => {
    expect(f('RM 900')).toBe('RM 900')
    expect(f('RM 9000')).toBe('RM 9,000')
    expect(f('RM 90,000')).toBe('RM 90,000')
    expect(f('RM 9,0000')).toBe('RM 90,000')
    expect(f('RM 9,00')).toBe('RM 900')
    expect(f('RM 9000 - 12000')).toBe('RM 9,000 - 12,000')
    expect(f('1500000')).toBe('1,500,000')
  })
  it('leaves words, "k" and decimals alone', () => {
    for (const s of ['', 'Negotiable', '4k - 5k', 'RM 800', 'RM 3,500 - 4,500', 'RM 3,500.50', 'RM 4,000, bonus']) {
      expect(f(s)).toBe(s)
    }
  })
  it('keeps the cursor beside the same digit', () => {
    // typed the 4th zero at the end
    expect(formatSalary('RM 9000', 7)).toEqual({ text: 'RM 9,000', caret: 8 })
    // typed "1" in front of 9,000 -> cursor after the 1
    expect(formatSalary('RM 19,000', 4)).toEqual({ text: 'RM 19,000', caret: 4 })
    // cursor in the words before the number stays put
    expect(formatSalary('RM 9000 - 4000', 2)).toEqual({ text: 'RM 9,000 - 4,000', caret: 2 })
    // cursor after the dash moves with the added comma
    expect(formatSalary('RM 9000 - 4000', 10)).toEqual({ text: 'RM 9,000 - 4,000', caret: 11 })
  })
})

describe('salaryInput', () => {
  it('backspace on a comma removes the digit before it', () => {
    // "RM 9,000" with the cursor after the comma; backspace removes the comma -> the 9 goes instead
    expect(salaryInput('RM 9,000', 'RM 9000', 4)).toEqual({ text: 'RM 000', caret: 3 })
    expect(salaryInput('RM 19,000', 'RM 19000', 5)).toEqual({ text: 'RM 1,000', caret: 4 })
  })
  it('normal typing just formats', () => {
    expect(salaryInput('RM 900', 'RM 9000', 7)).toEqual({ text: 'RM 9,000', caret: 8 })
    expect(salaryInput('RM 9,000', 'RM 9,00', 7)).toEqual({ text: 'RM 900', caret: 6 })
  })
})

// 8 Dec (exploratory testing P3)
describe('salary box: comma left in front, Delete, ranges', () => {
  it('drops a comma left in front of a number', () => {
    // "RM 9,000", caret before the comma, Backspace deletes the 9 -> "RM ,000" must not stay
    expect(salaryInput('RM 9,000', 'RM ,000', 3)).toEqual({ text: 'RM 000', caret: 3 })
    expect(f('RM ,000')).toBe('RM 000')
    // a comma after a number, or between words, stays
    expect(f('RM 4,000, bonus')).toBe('RM 4,000, bonus')
    expect(f('Negotiable, with bonus')).toBe('Negotiable, with bonus')
  })
  it('Delete on a comma removes the digit after it', () => {
    // "RM 19,000", caret before the comma (index 5), Delete -> "RM 19000" -> the first 0 goes instead
    expect(salaryInput('RM 19,000', 'RM 19000', 5, 'deleteContentForward')).toEqual({ text: 'RM 1,900', caret: 6 })
    // Backspace with the caret after the comma still removes the digit before it
    expect(salaryInput('RM 19,000', 'RM 19000', 5, 'deleteContentBackward')).toEqual({ text: 'RM 1,000', caret: 4 })
  })
  it('only a dash or "to" between two numbers is a range', () => {
    for (const s of ['RM 9,000 - 2,000', 'RM 5000 to 3000', '5k - 4k', 'RM 4,500 – RM 3,500']) expect(salaryReversed(s)).toBe(true)
    for (const s of ['', 'RM 3,500 - 4,500', 'RM 5000 (approx USD 1100)', '4k - 3500', 'RM 3,500 - 4,500, 13th month', 'Negotiable',
      'RM 3000, 9-6 Mon-Fri', 'Working 10-7, RM 2800'])
      expect(salaryReversed(s)).toBe(false)
  })
})
