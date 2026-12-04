// 4 Dec (audit): the server's link rules (backend/app/routers/profile.py _check_link, _other_links), checked before
// saving so the bad box can be marked. shared/link-cases.json is read by the tests on both sides, so they stay equal.
export const FULL = /^https?:\/\/[^\s/]+\.\S+$/i
const MUST_HAVE = { linkedin_url: 'linkedin.com/', portfolio_url: '', other: '' }

// LinkedIn and portfolio may be empty; another link always has an address (an empty row is dropped before this)
export function linkOk(field, url) {
  const u = (url || '').trim()
  if (!u) return field !== 'other'
  return FULL.test(u) && u.toLowerCase().includes(MUST_HAVE[field] ?? '')
}
