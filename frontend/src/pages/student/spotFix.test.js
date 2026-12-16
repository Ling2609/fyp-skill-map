import { describe, expect, it } from 'vitest'
import { endTableAtProse, normaliseFinishRow, splitSpotFix } from './spotFix'

describe('endTableAtProse', () => {
  it('ends the table before a note written straight under it', () => {
    const md = '| Step | What |\n|---|---|\n| 1 | Learn it |\n*The ad does not ask for GraphQL.*\nNext'
    expect(endTableAtProse(md)).toBe('| Step | What |\n|---|---|\n| 1 | Learn it |\n\n*The ad does not ask for GraphQL.*\nNext')
  })
  it('leaves a table that already ends with a blank line alone', () => {
    const md = '| a | b |\n|---|---|\n| 1 | 2 |\n\nText'
    expect(endTableAtProse(md)).toBe(md)
  })
})

describe('splitSpotFix', () => {
  it('puts Spot and Fix on their own lines when they are in one paragraph', () => {
    const out = splitSpotFix('1. Hard-coding URLs — routes break. Spot: 404s on routes you think exist. Fix: use path parameters.')
    expect(out.split('\n')).toEqual([
      '1. Hard-coding URLs — routes break',
      '   - **Spot it:** 404s on routes you think exist.',
      '   - **Fix:** use path parameters.',
    ])
  })

  it('handles the italic labels written on their own lines', () => {
    const out = splitSpotFix('1. **Skipping validation** – crashes later.\n   *Spot:* AttributeError when a field is missing.\n   *Fix:* define a Pydantic model.')
    expect(out.split('\n')).toEqual([
      '1. **Skipping validation** – crashes later',
      '   - **Spot it:** AttributeError when a field is missing.',
      '   - **Fix:** define a Pydantic model.',
    ])
  })

  it('leaves a list without Spot and Fix exactly as it was', () => {
    const md = '- first point\n- second point'
    expect(splitSpotFix(md)).toBe(md)
  })

  it('keeps the second item of the list separate', () => {
    const md = '1. A. Spot: x. Fix: y.\n2. B. Spot: z. Fix: w.'
    expect(splitSpotFix(md).split('\n').filter(l => /^\d\./.test(l))).toEqual(['1. A', '2. B'])
  })
})

describe('normaliseFinishRow', () => {
  it('moves "Add it to SkillMap" into the action cell and leaves the number slot empty', () => {
    const row = '| Add it to SkillMap | Add the project to My Profile | 10 min | API shows on My Profile |'
    expect(normaliseFinishRow(row)).toBe('|  | Add it to SkillMap: Add the project to My Profile | 10 min | API shows on My Profile |')
  })

  it('leaves the step rows untouched', () => {
    const md = '| 1 | Install FastAPI | 1 h | it prints |'
    expect(normaliseFinishRow(md)).toBe(md)
  })
})
