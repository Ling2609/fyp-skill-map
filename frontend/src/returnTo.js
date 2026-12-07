// 8 Dec (exploratory testing P2): a link into the app (a job, a bookmark, a link in an email, a page whose session
// ran out) is remembered while the user signs in, and opened afterwards instead of the Dashboard.
// Only a page of this app is accepted: a path starting with one "/" (not "//host", not "/\host", no scheme), and not
// a sign-in page itself. Anything else returns null, so Sign in falls back to /dashboard.
const PUBLIC = ['/', '/login', '/register', '/forgot-password', '/verify-email']

export function safeReturn(path) {
  if (typeof path !== 'string' || path.length > 500) return null
  if (!path.startsWith('/') || path.startsWith('//') || path.includes('\\') || [...path].some(c => c.charCodeAt(0) < 32)) return null
  const pathname = path.split(/[?#]/)[0]
  if (PUBLIC.includes(pathname)) return null
  return path
}
