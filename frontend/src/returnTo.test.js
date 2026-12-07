import { describe, expect, it } from 'vitest'
import { safeReturn } from './returnTo'

// 8 Dec (exploratory testing P2): Sign in reopens only pages of this app
describe('safeReturn', () => {
  it('keeps a page of the app, with its query', () => {
    expect(safeReturn('/jobs/skillmap-faf4e6ef7c83')).toBe('/jobs/skillmap-faf4e6ef7c83')
    expect(safeReturn('/profile?tab=projects')).toBe('/profile?tab=projects')
  })
  it('refuses other sites, odd paths and the sign-in pages', () => {
    for (const p of [null, undefined, '', 'https://evil.example', '//evil.example', '/' + String.fromCharCode(92) + 'evil.example', 'jobs/1',
      '/login', '/login?expired=1', '/register', '/', '/verify-email', 'javascript:alert(1)', '/a\nb'])
      expect(safeReturn(p)).toBeNull()
  })
})
