import { describe, expect, it } from 'vitest'
import { formatSalary, salaryInput } from './salary'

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
