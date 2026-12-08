import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import PlanTrail from './PlanTrail'

// 8 Dec (her test, Mintel): the dots stop at 14, so the strip said "14 of 40 ... Nothing is missing"
describe('PlanTrail', () => {
  it('counts from the gap, not from the capped dots', () => {
    const dots = Array.from({ length: 14 }, (_, i) => ({ name: `S${i}`, have: true }))
    render(<PlanTrail plan={{ skill: 'CrewAI', have: 19, of: 40, dots }} />)
    expect(screen.getByText(/You already have 19 of 40/)).toBeInTheDocument()
    expect(screen.getByText(/21 still missing/)).toBeInTheDocument()
    expect(screen.queryByText(/Nothing is missing/)).toBeNull()
  })

  it('names the missing skills when the dots list them all', () => {
    const dots = [{ name: 'Python', have: true }, { name: 'Docker', have: false }]
    render(<PlanTrail plan={{ skill: 'Docker', have: 1, of: 2, dots }} />)
    expect(screen.getByText(/Still missing: Docker/)).toBeInTheDocument()
  })
})
