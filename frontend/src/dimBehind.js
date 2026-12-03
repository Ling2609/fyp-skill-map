// 3 Dec (her request): when a dropdown, menu or pop-over opens over the page, everything behind it darkens a little,
// so the eye goes to what was opened; closing it brings the page back. One watcher for the whole app (like
// keepInView.js), so every pop-up is covered without opting in.
//
// How: a fixed dim layer (.dim-scrim) sits over the page. The open pop-up is lifted above it: if it sits inside a
// stacking context (the glass header, a fixed bar), that outermost context is lifted instead, since nothing inside
// it can rise above its own context. Dialogs keep their own backdrop and tooltips are left alone.
const POPUP = '[role="menu"], [role="listbox"], [data-keep-in-view], [popover]'
const SCRIM_Z = 50

const floating = (el) => {
  if (!(el instanceof HTMLElement) || el.closest('[role="dialog"], [aria-modal="true"], .recharts-wrapper')) return false
  if (el.matches('[popover]') && !el.matches(':popover-open')) return false
  const cs = getComputedStyle(el)
  if (!/absolute|fixed/.test(cs.position) && !el.matches('[popover]')) return false
  const r = el.getBoundingClientRect()
  return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'
}

const makesContext = (el) => {
  const cs = getComputedStyle(el)
  return (cs.position !== 'static' && cs.zIndex !== 'auto') || cs.isolation === 'isolate' || Number(cs.opacity) < 1 ||
    cs.transform !== 'none' || cs.filter !== 'none' || (cs.backdropFilter && cs.backdropFilter !== 'none') ||
    (cs.webkitBackdropFilter && cs.webkitBackdropFilter !== 'none') || /paint|layout|strict|content/.test(cs.contain)
}

function openPopup() {
  for (const el of document.querySelectorAll(POPUP)) if (floating(el)) return el
  for (const btn of document.querySelectorAll('[aria-expanded="true"]')) {
    const own = btn.getAttribute('aria-controls') && document.getElementById(btn.getAttribute('aria-controls'))
    if (own && floating(own)) return own
    for (const sib of btn.parentElement?.children || []) if (sib !== btn && floating(sib)) return sib
  }
  return null
}

let scrim = null
let lifted = null

function lift(el) {
  if (lifted === el) return
  drop()
  lifted = el
  el.dataset.dimZ = el.style.zIndex
  el.dataset.dimPos = el.style.position
  if (getComputedStyle(el).position === 'static') el.style.position = 'relative'
  el.style.zIndex = String(SCRIM_Z + 1)
}

function drop() {
  if (!lifted) return
  lifted.style.zIndex = lifted.dataset.dimZ || ''
  lifted.style.position = lifted.dataset.dimPos || ''
  delete lifted.dataset.dimZ
  delete lifted.dataset.dimPos
  lifted = null
}

let queued = false
function update() {
  if (queued) return
  queued = true
  requestAnimationFrame(() => {
    queued = false
    const pop = openPopup()
    if (!pop) { drop(); scrim?.classList.remove('on'); return }
    // the outermost ancestor that is its own stacking context, else the pop-up itself
    let top = pop
    for (let a = pop.parentElement; a && a !== document.body; a = a.parentElement) if (makesContext(a)) top = a
    lift(top)
    scrim.classList.add('on')
  })
}

export function startDimBehind() {
  if (typeof window === 'undefined' || !window.MutationObserver) return
  scrim = document.createElement('div')
  scrim.className = 'dim-scrim'
  scrim.setAttribute('aria-hidden', 'true')
  // a tap on the dim layer closes what is open: most pop-ups already close on a press outside; for any that don't,
  // Escape and then the open button are tried
  scrim.addEventListener('click', () => {
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    requestAnimationFrame(() => { if (openPopup()) document.querySelector('[aria-expanded="true"]')?.click() })
  })
  document.body.appendChild(scrim)
  new MutationObserver(update).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'style', 'hidden', 'open', 'aria-expanded'] })
  document.addEventListener('toggle', update, true)
  update()
}
