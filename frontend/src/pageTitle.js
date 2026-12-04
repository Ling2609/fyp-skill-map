// 4 Dec (audit, WCAG 2.4.2 Page Titled and 2.4.3 Focus Order): every page names itself in the browser tab, and after
// moving to another page the keyboard and screen-reader focus starts at that page's heading, not on the link that
// was just used. One watcher for the whole app, started in main.jsx with the router.
//  - Pages with a fixed name use the name the menu gives them (below). Pages about one thing (a job, an applicant)
//    use their own heading, so the tab says which job it is; the title follows the heading once its data loads.
//  - Focus moves only after a page change, never on the first load, and only when focus is not already inside the
//    new page (a page that puts the cursor in its first box keeps it there).
const NAMES = {
  '/login': 'Sign in', '/register': 'Create account', '/forgot-password': 'Reset your password', '/verify-email': 'Verify your email',
  '/privacy': 'Privacy notice', '/setup': 'Set up your studies', '/dashboard': 'Dashboard', '/profile': 'My Profile',
  '/profile/settings': 'Profile & privacy', '/profile/preview': 'What employers see', '/recommend': 'Job Matches',
  '/applications': 'My Applications', '/chatbot': 'AI Assistant', '/my-plans': 'My Plans', '/account': 'Account settings',
  '/admin/users': 'Users', '/admin/academic': 'Academic structure', '/admin/workshop': 'Plan a workshop',
  '/admin/workshop/proposals': 'Workshops', '/employer/jobs': 'My Jobs', '/employer/post': 'Post a job',
}
const WATCH_MS = 4000            // how long a page's heading is followed while its data loads

const headingOf = () => {
  const h = document.querySelector('#main h1') || document.querySelector('h1')
  if (!h) return null
  const r = h.getBoundingClientRect()
  return r.width > 0 && r.height > 0 ? h : null
}
const clean = (t) => t.replace(/\s+/g, ' ').trim()

let watcher = null
function follow(pathname, move) {
  watcher?.disconnect()
  const fixed = NAMES[pathname] || (/^\/employer\/jobs\/\d+\/edit$/.test(pathname) ? 'Edit job' : null)
  let moved = !move
  const apply = () => {
    const h = headingOf()
    const name = fixed || (h && clean(h.textContent)) || ''
    const title = name ? `${name} · SkillMap` : 'SkillMap'
    if (document.title !== title) document.title = title
    if (!h || !move) return
    const at = document.activeElement
    const lost = !at || at === document.body
    // the router reports the change before the new page draws, and a page may redraw its heading when its data
    // arrives: so while the page is followed, focus that was dropped with an old heading goes to the current one
    if ((!moved && (lost || !document.getElementById('main')?.contains(at))) || (moved && lost)) {
      moved = true
      if (!h.hasAttribute('tabindex')) h.setAttribute('tabindex', '-1')
      h.focus({ preventScroll: true })
    } else if (!moved) moved = true
  }
  apply()
  watcher = new MutationObserver(apply)
  watcher.observe(document.body, { subtree: true, childList: true, characterData: true })
  const mine = watcher
  setTimeout(() => { if (watcher === mine) { mine.disconnect(); watcher = null } }, WATCH_MS)
}

export function startPageTitles(router) {
  if (typeof window === 'undefined' || !window.MutationObserver) return
  let last = window.location.pathname
  follow(last, false)
  router.subscribe((state) => {
    const p = state.location.pathname
    if (p === last) return            // a ?tab= change is the same page
    last = p
    follow(p, true)
  })
}
