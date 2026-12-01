import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import EmployerLeft, { AcceptedLeft, JobCancelled } from './EmployerLeft'

// 1 Dec: the "employer left" note must match what really happened on the job
const row = (accepted) => ({ company: 'Kenari Cloud', job_stats: accepted === undefined ? null : { applied: 4, shortlisted: 1, decided: 1, accepted } })
const text = (r, Note = EmployerLeft) => { const { container } = render(<p><Note r={r} /></p>); return container.textContent }

describe('EmployerLeft', () => {
  it('says no one was selected only when no one was accepted', () => {
    expect(text(row(0))).toBe('Kenari Cloud left SkillMap, so this job closed. They left before choosing anyone, so no one was selected.')
  })
  it('says another applicant was accepted', () => {
    expect(text(row(1))).toContain('They had already accepted another applicant, but left before deciding on yours.')
  })
  it('counts several accepted applicants', () => {
    expect(text(row(2))).toContain('They had already accepted 2 other applicants')
  })
  it('claims nothing it does not know when the count is missing', () => {
    const t = text(row(undefined))
    expect(t).toContain('They left before deciding on your application.')
    expect(t).not.toMatch(/no one|accepted/)
    expect(screen.getAllByText(/Kenari Cloud left SkillMap/).length).toBeGreaterThan(0)
  })
})

describe('JobCancelled', () => {
  it('says no one was selected only when no one was accepted', () => {
    expect(text(row(0), JobCancelled)).toBe('The job was closed without being filled. No one was selected.')
  })
  it('never says "without being filled" after someone was accepted', () => {
    const t = text(row(1), JobCancelled)
    expect(t).toBe('The job was closed. Kenari Cloud accepted another applicant and stopped hiring for it, so you were not selected.')
    expect(t).not.toMatch(/no one|without being filled/i)
  })
  it('claims nothing it does not know when the count is missing', () => {
    expect(text(row(undefined), JobCancelled)).toBe('The job was closed. You were not selected.')
  })
})

describe('AcceptedLeft', () => {
  const steps = (shortlisted) => ({ company: 'Kenari Cloud', progress: { steps: [{ key: 'applied', at: '2026-11-10' },
    { key: 'shortlisted', at: shortlisted }, { key: 'decision', at: '2026-11-28' }] } })
  it('dates the contact details from the shortlist when there was one', () => {
    expect(text(steps('2026-11-20'), AcceptedLeft)).toContain('showed them your contact details when they shortlisted you')
  })
  it('from the acceptance when the student was accepted straight away', () => {
    expect(text(steps(null), AcceptedLeft)).toContain('showed them your contact details when they accepted you')
  })
})
