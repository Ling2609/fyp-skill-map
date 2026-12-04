import { Link } from 'react-router-dom'

// The two parts of the outside-application question (logic in useOutsideApplication.js).
// Under the Apply button
export function OutsideStatus({ o }) {
  if (o.rec) {
    return (
      <p className="m-0 whitespace-nowrap text-[13px] text-emerald-700">
        {/* 3 Dec (her review): short enough to sit under the Apply button */}
        ✓ Recorded · <Link to="/applications" state={{ from: 'Job Detail' }} className="font-medium underline underline-offset-2">My Applications</Link>
      </p>
    )
  }
  // 20 Oct (her review): not while the question is showing (it asked the same thing twice), and worded so it reads as
  // a way to record an earlier application, not as a second button next to Apply
  if (o.asking || !o.clicked) return null      // her pick: only after she has clicked "Apply on …" for this job
  return (
    <button type="button" onClick={o.record} disabled={o.busy}
      className="whitespace-nowrap text-[13px] text-ink-soft hover:text-blue-700 disabled:opacity-40">
      {/* 3 Dec (her review): a little larger and darker, so it is seen without competing with Apply */}
      Already applied? <span className="font-semibold text-blue-700 underline underline-offset-2">Record it</span>
    </button>
  )
}

// The question, in the job header
export function OutsideBanner({ o, site, company }) {
  if (!o.asking || o.rec) return null
  return (
    <div className="mt-4">
      {/* 3 Dec (her review: the pale blue box was easy to miss): the gold of the Preview strip, an icon, bold question */}
      <div role="region" aria-label="Did you apply?" className="outside-ask preview-note flex flex-wrap items-center justify-between gap-3 rounded-xl px-4 py-3">
        <p className="m-0 flex items-center gap-2.5 text-sm text-ink">
          <span className="preview-ic" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="9" /><path d="M9.5 9.2a2.6 2.6 0 0 1 5 .9c0 1.7-2.5 2.3-2.5 3.9M12 17h.01" /></svg></span>
          <b className="font-semibold">Did you apply on {site || 'the employer\'s site'}?</b>
        </p>
        <div className="flex gap-2">
          <button type="button" onClick={o.record} disabled={o.busy}
            className="text-sm font-medium text-white bg-blue-700 hover:bg-blue-800 rounded-lg px-3 py-1.5 disabled:opacity-40">Yes, I applied</button>
          <button type="button" onClick={o.notYet}
            className="text-sm font-medium text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-lg px-3 py-1.5">Not yet</button>
        </div>
      </div>
      <p className="text-xs text-slate-500 mt-1.5">Saved to My Applications so you can keep track. {company || 'The employer'} will not see it, so you update the status yourself.</p>
    </div>
  )
}
