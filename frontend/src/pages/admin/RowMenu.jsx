import { useCallback, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

// The "⋯" button at the end of a Users row (7 Oct, her pick B): one button per row, so the table keeps no room for
// buttons a row doesn't have. Few actions shown directly, more behind a kebab menu (uxdesign.cc, "Let's design data
// tables"); the actions column is narrow and last (EUI table layout guidelines). The menu is positioned on the
// screen (not inside the list), so it isn't cut off by the list's scroll area; it opens upwards near the bottom.
// 13 Oct (her review: the first item looked greyed out, as if disabled): the grey focus band shows only for keyboard
// users (focus-visible), not when the menu is opened with the mouse.
// items: [{ label, onSelect, danger?, success? }] (danger red, success green: 13 Oct, Close job red / Reopen job green). Esc, a click outside closes it; scrolling keeps it anchored; arrow keys move between items.
export default function RowMenu({ label, items, disabled }) {
  const [pos, setPos] = useState(null)          // null = closed; else { top | bottom, right }
  const button = useRef(null)
  const menu = useRef(null)

  const open = useCallback(() => {
    const r = button.current.getBoundingClientRect()
    // 29 Nov (pop-up check): on a phone the bottom tab bar covers the foot of the screen, so the room below ends at it
    const bar = document.querySelector('.sb-nav')
    const floor = bar && getComputedStyle(bar).display !== 'none' && window.innerWidth < 640 ? bar.getBoundingClientRect().top : window.innerHeight
    const below = floor - r.bottom > 44 * items.length + 16
    setPos({ right: Math.max(8, Math.min(window.innerWidth - r.right, window.innerWidth - Math.min(208, window.innerWidth - 16) - 8)), ...(below ? { top: r.bottom + 4 } : { bottom: window.innerHeight - r.top + 4 }) })
  }, [items.length])
  const close = (refocus) => { setPos(null); if (refocus) button.current?.focus() }

  useEffect(() => {
    if (!pos) return
    menu.current?.querySelector('[role="menuitem"]')?.focus({ preventScroll: true })
    const onDown = (e) => { if (!menu.current?.contains(e.target) && !button.current?.contains(e.target)) close() }
    const onScroll = event => { if (!menu.current?.contains(event.target)) open() }
    window.addEventListener('pointerdown', onDown)
    window.addEventListener('scroll', onScroll, true)
    window.addEventListener('resize', onScroll)
    return () => {
      window.removeEventListener('pointerdown', onDown)
      window.removeEventListener('scroll', onScroll, true)
      window.removeEventListener('resize', onScroll)
    }
  }, [pos, open])

  const onKey = (e) => {
    const all = [...menu.current.querySelectorAll('[role="menuitem"]')]
    const i = all.indexOf(document.activeElement)
    if (e.key === 'Escape') { e.preventDefault(); close(true) }
    else if (e.key === 'ArrowDown') { e.preventDefault(); all[(i + 1) % all.length].focus() }
    else if (e.key === 'ArrowUp') { e.preventDefault(); all[(i - 1 + all.length) % all.length].focus() }
    else if (e.key === 'Tab') close()
  }

  return (
    <>
      {/* 25 Oct (her review: "make the ⋯ button a bit more obvious"): darker border and dots, larger dots, a tooltip */}
      <button ref={button} type="button" aria-label={label} title="More actions" aria-haspopup="menu" aria-expanded={!!pos} disabled={disabled}
        onClick={() => (pos ? close() : open())}
        className={`row-menu-trigger w-8 h-8 min-w-8 shrink-0 inline-flex items-center justify-center rounded-lg border border-slate-300 text-slate-700 shadow-sm hover:bg-slate-100 hover:border-slate-400 hover:text-slate-900 disabled:opacity-50 ${pos ? 'bg-slate-100 border-slate-400' : 'bg-white'}`}>
        <svg aria-hidden="true" className="w-[18px] h-[18px] shrink-0" viewBox="0 0 20 20" fill="currentColor">
          <circle cx="4" cy="10" r="2" /><circle cx="10" cy="10" r="2" /><circle cx="16" cy="10" r="2" />
        </svg>
      </button>
      {/* 25 Nov (axe, rule "region"): drawn inside the page's <main> landmark, not at the end of <body>, so screen
          readers moving by landmark don't miss it. Still position: fixed (main has no transform), so it stays in view */}
      {pos && createPortal(
        <div ref={menu} role="menu" aria-label={label} onKeyDown={onKey} style={{ position: 'fixed', ...pos }}
          className="z-40 w-52 max-w-[calc(100vw-16px)] bg-white border border-slate-200 rounded-xl shadow-lg p-1.5 text-sm text-left whitespace-normal">
          {items.map(it => (
            <button key={it.label} type="button" role="menuitem" tabIndex={-1}
              onClick={() => { close(); it.onSelect() }}
              className={`block w-full text-left px-3 py-2 rounded-lg focus:outline-none hover:bg-slate-100 focus-visible:bg-slate-100 ${
                it.danger ? 'text-rose-700' : it.success ? 'text-emerald-700' : 'text-slate-700'}`}>
              {it.label}
            </button>
          ))}
        </div>, document.getElementById('main') || document.body
      )}
    </>
  )
}


