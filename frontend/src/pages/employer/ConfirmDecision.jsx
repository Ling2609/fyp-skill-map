import { useEffect, useState } from 'react'
import ReasonPicker from './ReasonPicker'
import { reasonOk } from './reasons'
import { Busy } from '../../components/Spinner'

// The "are you sure" for Accepted / Rejected (statusChange.jsx): says what the student will see; Esc or a click
// outside cancels; the action button names the action (as ReasonDialog.jsx, Primer).
// 14 Oct (transparency flow): Rejected also offers a reason (ReasonPicker). title / see override the wording for
// several applicants at once (Applicants.jsx). onConfirm({ reason, note })
export default function ConfirmDecision({ app, d, busy, onConfirm, onCancel, title, text }) {
  const [why, setWhy] = useState({ reason: null, note: '' })
  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape' && !busy) onCancel() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [busy, onCancel])
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/30" onMouseDown={() => { if (!busy) onCancel() }}>
      <div role="alertdialog" aria-modal="true" aria-labelledby="decide-title" aria-describedby="decide-text"
        onMouseDown={e => e.stopPropagation()} className="app-modal-shell bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[calc(100dvh-2rem)] flex flex-col overflow-hidden">
        <div className="app-modal-body min-h-0 overflow-y-auto px-6 pt-5 pb-4">
          <h2 id="decide-title" className="text-base font-semibold text-slate-900">{title || `${d.action.replace('Mark as', `Mark ${app.name} as`)}?`}</h2>
          <p id="decide-text" className="text-sm text-slate-600 mt-1.5 leading-relaxed">
            {text || <>They will see <b>"{d.see}"</b> for {app.job_title} on their My Applications page straight away.{d.extra || ''}</>}
          </p>
          {d.danger && <div className="mt-4"><ReasonPicker value={why} onChange={setWhy} many={!app}
            full={!!app && app.total > 0 && app.have === app.total} name={app?.name} /></div>}
        </div>
        <div className="app-modal-footer shrink-0 flex flex-wrap justify-end gap-2 px-6 pb-5 pt-3 bg-white rounded-b-2xl">
          <button type="button" onClick={onCancel} disabled={busy}
            className="acad-btn plain min-h-11">Cancel</button>
          <button type="button" autoFocus={!d.danger} onClick={() => onConfirm(why)} disabled={busy || !reasonOk(why)}
            className={`acad-btn min-h-11 disabled:opacity-50 ${d.danger ? 'red' : 'solid'}`}>
            {busy ? <Busy>Saving…</Busy> : d.action}
          </button>
        </div>
      </div>
    </div>
  )
}
