import { describe, expect, it, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { CompanyChecks } from './CompanyChecks'

// 8 Dec: Look up copies the SSM number as it opens MyData SSM, so the career office only pastes it there
describe('CompanyChecks: Look up', () => {
  it('copies the SSM number and still opens MyData SSM in a new tab', async () => {
    const writeText = vi.fn().mockResolvedValue()
    Object.assign(navigator, { clipboard: { writeText } })
    render(<CompanyChecks u={{ role: 'employer', company_ssm: '202301234567', company_website: '' }} />)
    const link = screen.getByRole('link', { name: /Look up on MyData SSM/ })
    expect(link).toHaveAttribute('href', 'https://www.mydata-ssm.com.my/homePage')
    expect(link).toHaveAttribute('target', '_blank')
    fireEvent.click(link)
    expect(writeText).toHaveBeenCalledWith('202301234567')
    expect(await screen.findByRole('link', { name: /copied: paste it/ })).toBeInTheDocument()
  })
})
