// 4 Dec (audit, WCAG 2.4.3 / 2.1.2): a pop-up that says aria-modal="true" keeps the keyboard inside it, the way a
// native <dialog> opened with showModal() does. One watcher for the whole app (like dimBehind.js), so every custom
// pop-up is covered without editing it:
//  - when one opens, focus moves into it (its [autofocus] box, else its first control) unless it is already inside;
//  - Tab and Shift+Tab wrap around inside the top pop-up instead of reaching the page behind;
//  - when it closes, focus goes back to what had it before (usually the button that opened it).
// Menus, list boxes, top-layer pop-overs and toasts opened from inside a pop-up are left alone.
const MODAL = '[aria-modal="true"]'
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), ' +
  'textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"]), [contenteditable="true"]'
const OUTSIDE_OK = '[role="menu"], [role="listbox"], [popover], [role="status"], [role="alert"], .toast'

const shown = (el) => {
  const r = el.getBoundingClientRect()
  const cs = getComputedStyle(el)
  return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'
}
const topModal = () => [...document.querySelectorAll(MODAL)].filter(m => !m.matches('dialog') && shown(m)).pop()
const controls = (m) => [...m.querySelectorAll(FOCUSABLE)].filter(el => shown(el) && !el.closest('[inert]'))

let current = null       // the pop-up focus was last moved into
let before = null        // what had focus before it opened

function enter(m) {
  if (m.contains(document.activeElement)) return
  const first = m.querySelector('[autofocus]') || controls(m)[0]
  if (first) first.focus({ preventScroll: true })
  else { if (!m.hasAttribute('tabindex')) m.setAttribute('tabindex', '-1'); m.focus({ preventScroll: true }) }
}

function update() {
  const m = topModal()
  if (m && m !== current) {
    if (!current) before = document.activeElement
    current = m
    requestAnimationFrame(() => { if (current === m && m.isConnected) enter(m) })
  } else if (!m && current) {
    current = null
    const back = before; before = null
    // only if focus was lost with the pop-up (it sits on <body>), so a page that moved focus itself is not overruled
    requestAnimationFrame(() => {
      if ((document.activeElement === document.body || !document.activeElement) && back?.isConnected) back.focus({ preventScroll: true })
    })
  }
}

function onKey(e) {
  if (e.key !== 'Tab') return
  const m = topModal()
  if (!m) return
  const list = controls(m)
  if (!list.length) { e.preventDefault(); return }
  const first = list[0], last = list[list.length - 1], at = document.activeElement
  if (!m.contains(at)) { if (!at?.closest(OUTSIDE_OK)) { e.preventDefault(); (e.shiftKey ? last : first).focus() } return }
  if (e.shiftKey && (at === first || at === m)) { e.preventDefault(); last.focus() }
  else if (!e.shiftKey && at === last) { e.preventDefault(); first.focus() }
}

function onFocusIn(e) {
  const m = topModal()
  if (!m || m.contains(e.target) || e.target.closest?.(OUTSIDE_OK)) return
  enter(m)                 // a click or script put focus behind the pop-up: bring it back
}

export function startModalFocus() {
  if (typeof window === 'undefined' || !window.MutationObserver) return
  document.addEventListener('keydown', onKey, true)
  document.addEventListener('focusin', onFocusIn)
  new MutationObserver(update).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['aria-modal', 'hidden', 'style', 'class'] })
}
