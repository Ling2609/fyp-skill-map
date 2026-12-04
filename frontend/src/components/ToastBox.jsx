// 5 Dec (her review: toasts wrapped onto 2+ lines, on phones every one): the box sat at left 50% with no width, so it
// only ever had half the screen. One look for every toast (this hook, the employer's status change, "That page is
// for…"): as wide as its text up to 640px, the screen less 16px a side on phones (above the bottom tabs), a small
// tick or ! so success and failure read at a glance
export function ToastBox({ text, error = false, info = false, onUndo, onClose }) {
  return (
    <div role={error ? 'alert' : 'status'} className={`toast${error ? ' err' : ''}`}>
      <i aria-hidden="true" className="toast-i">
        {error ? '!' : info ? 'i' : <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 5 5 9-10" /></svg>}
      </i>
      <span className="toast-t">{text}</span>
      {onUndo && <button type="button" onClick={onUndo} className="toast-undo">Undo</button>}
      <button type="button" onClick={onClose} aria-label="Close" className="toast-x">×</button>
    </div>
  )
}
