import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import api from '../../api'
import Register from './Register'

// 7 Dec (exploratory testing X14): "This email address is already registered" marks the Email box, not only a banner
vi.mock('../../api', async (importOriginal) => ({
  ...(await importOriginal()),
  default: { get: vi.fn(), post: vi.fn() },
}))
vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
if (!window.matchMedia) vi.stubGlobal('matchMedia', () => ({ matches: true, addEventListener() {}, removeEventListener() {} }))

describe('Register', () => {
  it('marks the Email box when the email is already registered', async () => {
    api.get.mockResolvedValue({ data: { available: true, message: 'This username is available.' } })
    api.post.mockRejectedValue({ response: { status: 400, data: { detail: 'This email address is already registered.' } } })
    render(<MemoryRouter><Register /></MemoryRouter>)
    const user = userEvent.setup()
    await user.type(screen.getByLabelText(/First Name/), 'Aina')
    await user.type(screen.getByLabelText(/Last Name/), 'Rahman')
    await user.type(screen.getByLabelText('Username'), 'aina.r')
    await waitFor(() => expect(api.get).toHaveBeenCalled(), { timeout: 2000 })
    await user.type(screen.getByLabelText(/^Email/), 'taken@example.com')
    await user.type(screen.getByLabelText('Password'), 'Long-pass-123')
    await user.type(screen.getByLabelText('Confirm password'), 'Long-pass-123')
    await user.click(screen.getByRole('checkbox'))
    await user.click(screen.getByRole('button', { name: /create account/i }))
    const email = screen.getByLabelText(/^Email/)
    await waitFor(() => expect(email).toHaveAttribute('aria-invalid', 'true'))
    expect(screen.getByText(/This email is already registered/)).toBeInTheDocument()
    expect(email).toHaveFocus()
    await user.type(email, 'x')                     // a changed email clears the mark
    expect(email).not.toHaveAttribute('aria-invalid')
  })
})
