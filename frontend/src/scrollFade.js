// 20 Nov (her request, for every page): anything that scrolls inside a card shows there is more, by fading its last
// visible item (and its first, once scrolled down). Marks scroll areas with data-fade="bottom|top|both"; the mask
// itself is in index.css. One small listener for the whole app, so no page has to opt in.
const isScroller = (el) => {
  if (!(el instanceof HTMLElement) || el === document.documentElement || el === document.body) return false
  const oy = getComputedStyle(el).overflowY
  return (oy === 'auto' || oy === 'scroll') && el.scrollHeight - el.clientHeight > 2
}

// 4 Dec (review): a box with its own solid background is not faded (the mask would fade the background too). Any colour
// format counts (rgb(), oklch() from a Tailwind v4 colour class...): only transparent or a see-through alpha is not solid
function opaqueBg(el) {
  const c = getComputedStyle(el).backgroundColor.replace(/\s/g, '')
  if (!c || c === 'transparent') return false
  const alpha = c.match(/^rgba\((?:[^,]+,){3}([\d.]+%?)\)$/) || c.match(/\/([\d.]+%?)\)$/)
  if (!alpha) return true
  return parseFloat(alpha[1]) >= (alpha[1].endsWith('%') ? 100 : 1)
}

function mark(el) {
  if (!(el instanceof HTMLElement)) return
  // 20 Nov (her review: "things blurry"): only lists inside a card fade; a page-level area that scrolls whole cards
  // (and a save bar at its foot) never does
  // 30 Nov (her review: "Sign in" faded under the sign-up form): the sign-in / register cards are forms, not lists; a
  // faded last line there reads as disabled, so they never fade (their own slim scrollbar shows there is more)
  // 4 Dec (her review: the page header showed through the Add project pop-up): a pop-up or form that scrolls is not a
  // list; and a mask fades the area's OWN background too, so one with a background of its own (a white panel) would
  // let the page behind show through. Those never fade
  if (!isScroller(el) || el.closest('.auth2, [role="dialog"], [aria-modal="true"], form') || el.querySelector('form')
    || opaqueBg(el)
    || el.querySelector('section, .emp-tile, [class*="rounded-2xl"], [class*="rounded-[24px]"]')) {
    if (el.dataset.fade) delete el.dataset.fade
    return
  }
  const top = el.scrollTop > 2
  const end = el.scrollTop + el.clientHeight >= el.scrollHeight - 2
  const v = top && !end ? 'both' : top ? 'top' : 'bottom'
  if (el.dataset.fade !== v) el.dataset.fade = v
}

let queued = false
function sweep() {
  if (queued) return
  queued = true
  requestAnimationFrame(() => {
    queued = false
    // lists, panels and text areas that scroll by themselves; skip form fields (their text should never fade)
    for (const el of document.querySelectorAll('#main *:not(textarea):not(select):not(input)')) {
      const oy = el.style.overflowY || ''
      if (el.dataset.fade || oy || el.scrollHeight > el.clientHeight + 2) mark(el)
    }
  })
}

// 29 Nov: the same cue sideways, for tab and chip rows that scroll on a phone (.x-scroll in index.css): the edge with more
// fades, and the chosen tab is scrolled into view once so it is never hidden past the edge
function markX(el) {
  const more = el.scrollWidth - el.clientWidth > 2
  // 8px slack: scroll-snap can rest a few pixels in, which is not "scrolled"
  const start = el.scrollLeft > 8, end = el.scrollLeft + el.clientWidth < el.scrollWidth - 8
  const v = !more ? '' : start && end ? 'both' : start ? 'start' : end ? 'end' : ''
  if ((el.dataset.xfade || '') !== v) { if (v) el.dataset.xfade = v; else delete el.dataset.xfade }
  const on = el.querySelector('[aria-selected="true"], [aria-pressed="true"]')
  // 29 Nov (her ask: show the tabs either side of the chosen one): a newly chosen tab glides to the middle of the row
  if (more && on && el.dataset.xseen !== on.textContent) {
    const first = !el.dataset.xseen
    el.dataset.xseen = on.textContent
    const a = el.getBoundingClientRect(), b = on.getBoundingClientRect()
    const left = el.scrollLeft + (b.left - a.left) - (a.width - b.width) / 2
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    el.scrollTo({ left, behavior: first || calm ? 'auto' : 'smooth' })
  }
}

export function startScrollFade() {
  document.addEventListener('scroll', (e) => { if (e.target instanceof HTMLElement && e.target.classList.contains('x-scroll')) markX(e.target) }, true)
  const sweepX = () => document.querySelectorAll('.x-scroll').forEach(markX)
  addEventListener('resize', sweepX)
  new MutationObserver(() => requestAnimationFrame(sweepX)).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['aria-selected', 'aria-pressed'] })

  document.addEventListener('scroll', (e) => mark(e.target), true)
  addEventListener('resize', sweep)
  new MutationObserver(sweep).observe(document.body, { childList: true, subtree: true })
  sweep()
}
