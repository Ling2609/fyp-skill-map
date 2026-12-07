import axios from 'axios'

// 2 Dec (code audit item 4): every request has a time limit, so a hung backend ends in the page's own "Couldn't
// load" message instead of a spinner that never stops. Reading a page: 20 s; the matching pages, which can be slow
// on a server that has just started: 60 s; anything that saves or asks the AI (chat, plans, PDFs, reading a job ad,
// skill suggestions): 120 s. A call that sets its own timeout keeps it.
export const TIMEOUT_READ = 20000, TIMEOUT_MATCHING = 60000, TIMEOUT_WRITE = 120000
const MATCHING = /^\/(recommend|skillgap)/
export function timeoutFor(method = 'get', url = '') {
  if (method.toLowerCase() !== 'get') return TIMEOUT_WRITE
  return MATCHING.test(url) ? TIMEOUT_MATCHING : TIMEOUT_READ
}

// 5 Dec (audit: the sign-in token sat in localStorage, where any script on the page could read it): the backend now
// keeps it in an httpOnly cookie that page scripts cannot read, and the browser sends it with every request
// (withCredentials). The app only remembers THAT someone is signed in (SIGNED_IN, no secret in it). Every request
// carries the X-SkillMap header: the backend refuses a change signed in by the cookie without it, which another
// website cannot add (backend/app/routers/auth.py, SESSION_COOKIE).
export const SIGNED_IN = 'signedIn'
export const isSignedIn = () => { try { return !!localStorage.getItem(SIGNED_IN) } catch { return false } }
export const signedInAs = () => { try { return localStorage.getItem(SIGNED_IN) } catch { return null } }

const api = axios.create({
  // Set VITE_API_URL in frontend/.env for Docker/deployment; falls back to local dev
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000',
  withCredentials: true,
  headers: { 'X-SkillMap': '1' },
})

api.interceptors.request.use((config) => {
  if (!config.timeout) config.timeout = timeoutFor(config.method, config.url)
  return config
})

// Token expired or invalid → clear it and send the user back to login,
// instead of each page showing a confusing error (e.g. "profile is empty").
// A wrong password on /auth/login is also a 401, so that one is left alone.
// Pages keep slow answers for a short while (pageCache.js), so moving between pages does not reload them (6 Oct).
// Any change to the profile (grades, projects, certificates) makes them out of date: drop them straight away.
export const PAGE_CACHE = 'pageCache'
export const SESSION_EXPIRED = 'skillmap-session-expired'
// 19 Oct (her report: coming back from the AI Assistant, the job page loaded again): the same answers are also kept
// in memory while the app is open, because sessionStorage has a size limit and is wiped whole when it is full.
// Each entry remembers whose token it was saved under, so another user signing in never sees it.
export const memoryCache = new Map()

api.interceptors.response.use(
  (response) => {
    const method = (response.config?.method || 'get').toLowerCase()
    if (method !== 'get' && response.config?.url?.startsWith('/profile')) { sessionStorage.removeItem(PAGE_CACHE); memoryCache.clear() }
    return response
  },
  (error) => {
    // 23 Oct (found by the Lighthouse run over every page): FastAPI's input checks (422) send `detail` as a LIST of
    // field errors. Pages show `detail` as text, and React can't draw a list of objects, so the whole page went blank.
    // Turn it into one plain sentence here, once for every page.
    const data = error.response?.data
    if (Array.isArray(data?.detail)) data.detail = "Something in that request was not valid. Go back and try again."
    const isLoginCall = error.config?.url?.includes('/auth/login')
    // On public pages (e.g. an old token while opening Register) just drop the token;
    // AuthContext handles that case, no need to reload the page to /login
    const onPublicPage = ['/', '/login', '/register', '/forgot-password', '/verify-email'].includes(window.location.pathname)
    if (error.response?.status === 401 && !isLoginCall && !onPublicPage && isSignedIn()) {
      localStorage.removeItem(SIGNED_IN)
      try { sessionStorage.clear() } catch { /* storage blocked */ }
      memoryCache.clear()
      // Password changed on another device (4 Oct): say so, instead of "session expired"
      const detail = typeof data?.detail === 'string' ? data.detail : ''
      const reason = detail.startsWith('Your password was changed') ? 'password'
        : detail.startsWith('This account has been deactivated') ? 'deactivated' : '1'
      const unhandled = window.dispatchEvent(new CustomEvent(SESSION_EXPIRED, { detail: reason, cancelable: true }))
      // 8 Dec (P2): the page is passed on, so Sign in can open it again (returnTo.js checks it)
      if (unhandled) window.location.href = `/login?expired=${reason}&next=${encodeURIComponent(window.location.pathname + (window.location.search || ""))}`
    }
    return Promise.reject(error)
  }
)

export default api
