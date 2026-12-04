import { describe, expect, it } from 'vitest'
import { happened, willHappen } from './deleteEffects'

// 1 Dec: the Delete-employer form and message say what really happens to THIS employer, never a fixed sentence
const e = (over = {}) => ({ jobs: 3, open_jobs: 2, waiting: 4, decided: 5, invitations: 1, has_website: true, has_ssm: true, ...over })

describe('willHappen', () => {
  it('lists every real effect with its count', () => {
    expect(willHappen(e())).toEqual([
      "This cannot be undone. Their name, email, username, password, website and SSM number are removed, so they cannot sign in.",
      '2 open jobs will close.',
      '4 applicants still waiting will see Not selected, with the reason that the employer left SkillMap.',
      '1 unanswered invitation will be withdrawn.',
      "The company name stays on 3 job ads and 5 decided applications, so students' records stay complete.",
    ])
  })
  it('names only the details the employer actually gave', () => {
    expect(willHappen(e({ has_website: false, has_ssm: false }))[0]).toBe("This cannot be undone. Their name, email, username and password are removed, so they cannot sign in.")
  })
  it('says nothing about applicants or invitations when there are none', () => {
    const t = willHappen(e({ open_jobs: 0, waiting: 0, invitations: 0, decided: 0, jobs: 1 })).join(' ')
    expect(t).toContain('None of their jobs is open.')
    expect(t).toContain('The company name stays on 1 job ad, so')
    expect(t).not.toMatch(/applicant|invitation|decided/)
  })
  it('an employer with no jobs affects no student', () => {
    const t = willHappen(e({ jobs: 0, open_jobs: 0, waiting: 0, decided: 0, invitations: 0 }))
    expect(t).toHaveLength(2)
    expect(t[1]).toBe('They have posted no jobs, so no student is affected.')
  })
})

describe('happened', () => {
  it('reports what the deletion changed', () => {
    expect(happened('Kenari', e())).toBe("Kenari's account was deleted. 2 jobs closed, 4 applicants told and 1 invitation withdrawn.")
  })
  it('adds nothing when nothing else changed, or when the counts are missing', () => {
    expect(happened('Kenari', e({ open_jobs: 0, waiting: 0, invitations: 0 }))).toBe("Kenari's account was deleted.")
    expect(happened('Kenari', undefined)).toBe("Kenari's account was deleted.")
  })
})
