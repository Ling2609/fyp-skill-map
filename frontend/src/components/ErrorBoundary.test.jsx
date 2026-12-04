// 30 Nov (audit): a page that throws shows a message with Reload instead of a blank screen
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import ErrorBoundary from './ErrorBoundary'

function Broken() { throw new Error('boom') }

describe('ErrorBoundary', () => {
  it('shows the page as normal when nothing fails', () => {
    render(<ErrorBoundary resetKey="/a"><p>Page</p></ErrorBoundary>)
    expect(screen.getByText('Page')).toBeTruthy()
  })
  it('shows a message with Reload when the page throws', () => {
    const quiet = vi.spyOn(console, 'error').mockImplementation(() => {})
    render(<ErrorBoundary resetKey="/a"><Broken /></ErrorBoundary>)
    expect(screen.getByRole('alert').textContent).toContain("This page could not load")
    expect(screen.getByRole('button', { name: 'Reload' })).toBeTruthy()
    quiet.mockRestore()
  })
  it('makes the automatic reload available again once a page has stayed up', () => {
    vi.useFakeTimers()
    sessionStorage.setItem('skillmap-chunk-reload', '1')
    render(<ErrorBoundary resetKey="/a"><p>Page</p></ErrorBoundary>)
    expect(sessionStorage.getItem('skillmap-chunk-reload')).toBe('1')
    vi.advanceTimersByTime(10000)
    expect(sessionStorage.getItem('skillmap-chunk-reload')).toBeNull()
    vi.useRealTimers()
  })
  it('tries again on another page', () => {
    const quiet = vi.spyOn(console, 'error').mockImplementation(() => {})
    const { rerender } = render(<ErrorBoundary resetKey="/a"><Broken /></ErrorBoundary>)
    rerender(<ErrorBoundary resetKey="/b"><p>Other page</p></ErrorBoundary>)
    expect(screen.getByText('Other page')).toBeTruthy()
    quiet.mockRestore()
  })
})
