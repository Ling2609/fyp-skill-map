// 20 Oct (her guide on pop-ups: a small confirm next to the button, not the browser's grey box): asks once, beside the
// thing that was clicked; the buttons say what they do. Place it inside a `relative` wrapper.
// 4 Dec (her review: every question the same): a bold question (title) and one line of what happens (text), as the
// centred ConfirmationDialog; on a narrow screen it keeps inside the window and the buttons share the width
export default function Popconfirm({ title, text, confirmLabel, cancelLabel = 'Cancel', onConfirm, onCancel, danger, align = 'left', above = false }) {
  return (
    <div role="alertdialog" aria-label={title || text}
      className={`absolute z-40 ${above ? 'bottom-full mb-2' : 'top-full mt-2'} ${align === 'right' ? 'right-0' : 'left-0'} w-max max-w-[min(22rem,calc(100vw-32px))] bg-white border border-line-strong rounded-2xl shadow-xl p-4 text-ink`}>
      {title && <p className="m-0 text-sm font-semibold">{title}</p>}
      {text && <p className={`m-0 text-sm text-ink-soft wrap-anywhere ${title ? 'mt-1' : ''}`}>{text}</p>}
      {/* 29 Nov (her review): the app's shared buttons (press motion included), each label on one line */}
      <div className="mt-4 flex flex-wrap justify-end gap-2 whitespace-nowrap max-sm:[&>*]:flex-1 max-sm:[&>*]:justify-center">
        <button type="button" onClick={onCancel} autoFocus
          className="acad-btn plain">{cancelLabel}</button>
        <button type="button" onClick={onConfirm}
          className={`acad-btn ${danger ? 'red' : 'solid'}`}>{confirmLabel}</button>
      </div>
    </div>
  )
}
