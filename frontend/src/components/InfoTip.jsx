import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

// ⓘ that opens on click or tap and stays until closed (14 Oct; Carbon "toggletip": opens on click or Enter, closes
// on Escape or a click outside; for supplementary text only, never what someone needs to act). Hover-only tooltips
// don't work on phones.
// 25 Oct (her report: the reply-record tip was cut off): the tip is placed on the screen itself (position: fixed, kept
// inside the window), so a card that hides its overflow can't cut it; it closes when the page scrolls or resizes.
const TIP_W = 256
// 1 Dec: icon + iconClass draw a custom mark instead of the ⓘ (Job Detail's "approved" seal); hover also opens it on a
// mouse (a tap or click still pins it open, for phones and keyboards)
export default function InfoTip({ label, children, icon = null, iconClass = '' }) {
  const [open, setOpen] = useState(false)
  const [pinned, setPinned] = useState(false)
  const [at, setAt] = useState(null)
  const box = useRef(null)
  const btn = useRef(null)
  const place = () => {
    if (!btn.current) return
    const r = btn.current.getBoundingClientRect()
    setAt({ top: r.bottom + 6, left: Math.max(8, Math.min(r.left, window.innerWidth - TIP_W - 8)) })
  }
  const toggle = () => {
    if (!open) place()
    setPinned(!open || !pinned)
    setOpen(o => !o || !pinned)
  }
  const hoverOpen = () => { if (icon && !open) { place(); setOpen(true) } }
  const hoverClose = () => { if (icon && !pinned) setOpen(false) }
  useEffect(() => {
    if (!open) return
    const onKey = (e) => { if (e.key === 'Escape') close() }
    const onClick = (e) => { if (!box.current?.contains(e.target) && !e.target.closest?.('[data-tip]')) close() }
    const close = () => { setOpen(false); setPinned(false) }
    document.addEventListener('keydown', onKey)
    document.addEventListener('mousedown', onClick)
    window.addEventListener('resize', close)
    document.addEventListener('scroll', close, true)
    return () => {
      document.removeEventListener('keydown', onKey); document.removeEventListener('mousedown', onClick)
      window.removeEventListener('resize', close); document.removeEventListener('scroll', close, true)
    }
  }, [open])
  return (
    <span ref={box} className="relative inline-flex align-middle">
      <button ref={btn} type="button" aria-label={label} aria-expanded={open} onClick={toggle}
        onMouseEnter={hoverOpen} onMouseLeave={hoverClose}
        className={icon ? iconClass : 'touch24 info-tip ml-1.5 w-4 h-4 rounded-full border border-blue-600 text-blue-700 text-[10px] font-bold leading-none inline-flex items-center justify-center hover:bg-blue-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-400'}>{icon || 'i'}</button>
      {/* 20 Nov (her report: the Reply-by tip showed nothing): a blurred header makes "fixed" relative to itself, so
          the tip is drawn at the page's root instead */}
      {open && at && createPortal(
        <span role="status" data-tip style={{ position: 'fixed', top: at.top, left: at.left, width: TIP_W }} className="z-60 rounded-lg bg-slate-900 text-white text-xs leading-relaxed px-3 py-2 shadow-lg">
          {children}
        </span>, document.getElementById('main') || document.body   // 25 Nov: inside <main> (axe "region")
      )}
    </span>
  )
}
