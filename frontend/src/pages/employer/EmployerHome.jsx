import { useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useToast } from '../../components/Toast'
import api from '../../api'
import PageHeader, { HeadStats } from '../../components/PageHeader'
import { useAuth } from '../../context/useAuth'
import EmployerDashboard from './EmployerDashboard'
import { errText } from '../student/profileUtils'
import RowMenu from '../admin/RowMenu'
import { CardSkeleton, LoadingLabel } from '../../components/Skeleton'
import { Busy } from '../../components/Spinner'
import { ErrorNotice } from '../../components/ui'

// Employer home (11 Oct; mock-up 9 Oct board 1). An employer the career office hasn't approved yet (or has rejected)
// sees only where they stand. An approved one sees the Dashboard (12 Oct, EmployerDashboard.jsx); My Jobs moved to
// /employer/jobs: their posts, open or closed, with applicant counts, View applicants and a ⋯ menu (Edit job, Close / Reopen; 13 Oct).
// 14 Oct (transparency flow): each open job shows its decision date; the menu adds Stop new applications / Take
// applications again and Move decision date (once); Close job asks why.
const JOB_COLS = <colgroup><col /><col className="w-34" /><col className="w-44" /><col className="w-36" /><col className="w-66" /></colgroup>
const fmtDate = (iso) => iso ? new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : ''

// 22 Oct (her review, option A of the mock-up): centred both ways, an icon in the sidebar's line style (an emoji looks
// different on each computer), and what happens next, as there is no approval email
function Waiting({ status, company }) {
  const rejected = status === 'rejected'
  return (
    <div className="flex-1 flex items-center justify-center px-8 py-16">
      <div className="bg-white border border-slate-200 rounded-2xl px-10 py-9 max-w-2xl text-center">
        <div className={`mx-auto w-14 h-14 rounded-full flex items-center justify-center mb-4 ${rejected ? 'bg-rose-50 text-rose-700' : 'bg-amber-50 text-amber-600'}`} aria-hidden="true">
          {rejected
            ? <svg className="w-7 h-7" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" /><path d="M9 9l6 6M15 9l-6 6" strokeLinecap="round" /></svg>
            : <svg className="w-7 h-7" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" strokeLinecap="round" strokeLinejoin="round" /></svg>}
        </div>
        <h1 className="text-xl font-semibold text-slate-900 text-balance">
          {rejected ? `${company || 'Your company'} was not approved to post jobs` : `${company || 'Your company'} is waiting for approval`}
        </h1>
        <p className="text-sm text-slate-600 mt-3 leading-relaxed">
          {rejected
            ? 'The career office reviewed your account and did not approve it.'
            : "The university's career office checks every company before it can post jobs."}
        </p>
        <p className="text-sm text-slate-600 mt-2 leading-relaxed">
          {rejected
            ? 'If you think this is a mistake, contact the career office.'
            : "Sign in again later. Once you're approved, this page becomes your Dashboard."}
        </p>
      </div>
    </div>
  )
}

const daysUntil = (iso) => Math.ceil((new Date(iso).getTime() - Date.now()) / 86400000)

// 20 Oct (T2): only the states the tab doesn't already say
function SpecialBadge({ children }) {
  return <span className="job-status-notice"><span aria-hidden="true" className="job-status-dot" />{children}</span>
}

// The promised decision date with the days left (red once it has passed with applicants waiting); for a closed job,
// when and why it closed
function DecideCell({ j }) {
  if (j.status !== 'open') {
    const why = CLOSE_REASONS.find(([k]) => k === j.close_reason)?.[1]
    return <p className="text-slate-600">{j.closed_at ? fmtDate(j.closed_at) : '-'}{why && <span className="block text-xs text-slate-500">{why}</span>}</p>
  }
  if (!j.decide_by) return <span className="text-slate-500">-</span>
  const days = daysUntil(j.decide_by)
  const late = j.past_date && j.waiting
  return (
    <p className={late ? 'text-rose-700 font-medium' : 'text-slate-800'}>
      <span className="whitespace-nowrap">{fmtDate(j.decide_by)}</span>
      <span className={`block whitespace-nowrap text-xs mt-0.5 ${late ? '' : 'text-slate-500'}`}>{late ? 'passed' : days <= 0 ? 'today' : `${days} day${days === 1 ? '' : 's'} left`}</span>
      {j.decide_extended && <span className="block text-xs text-slate-500">moved once</span>}
    </p>
  )
}

function JobSkills({ job }) {
  return (
    <span className="inline-flex flex-col gap-1 text-xs">
      <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-blue-800"><span aria-hidden="true" className="h-1.5 w-1.5 shrink-0 rounded-full bg-blue-600" />{job.required} required</span>
      {job.preferred > 0 && <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-teal-800"><span aria-hidden="true" className="h-1.5 w-1.5 shrink-0 rounded-full bg-teal-600" />{job.preferred} nice to have</span>}
    </span>
  )
}

// Closing a job (14 Oct, transparency flow; CareerPlug asks "Why are you closing this job?" with the same three
// answers): a reason is required, and every applicant still waiting is told the outcome with it. No silent close.
const CLOSE_REASONS = [
  ['filled_skillmap', 'Filled through SkillMap', 'You marked the person you hired as Accepted'],
  ['filled_other', 'Filled another way', 'You hired someone who did not apply here'],
  ['not_filling', 'Not filling now', 'On hold or cancelled'],
]
function Dialog({ title, busy, onCancel, children, action, onAction, disabled, wide = false, fit = false, danger = false }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/30" onMouseDown={() => { if (!busy) onCancel() }}>
      <div role="dialog" aria-modal="true" aria-labelledby="dlg-title" onMouseDown={e => e.stopPropagation()} className={`app-modal-shell bg-white rounded-2xl shadow-xl max-h-[calc(100dvh-2rem)] flex flex-col overflow-hidden ${fit ? 'w-full sm:w-fit max-w-2xl' : wide ? 'w-full max-w-2xl' : 'w-full max-w-xl'}`}>
        <div className="app-modal-body min-h-0 overflow-y-auto px-5 pt-5 pb-5 sm:px-7 sm:pt-6 sm:pb-6 leading-relaxed">
          <h2 id="dlg-title" className="text-base font-semibold text-slate-900">{title}</h2>
          {children}
        </div>
        <div className="app-modal-footer shrink-0 flex flex-wrap justify-end gap-2 px-5 py-4 sm:px-7 bg-slate-50 border-t border-slate-200 rounded-b-2xl">
          <button type="button" onClick={onCancel} disabled={busy} className="min-h-11 max-sm:flex-1 px-4 py-2 text-sm font-medium rounded-lg border border-slate-200 bg-white text-slate-700 hover:bg-slate-50">Cancel</button>
          <button type="button" onClick={onAction} disabled={busy || disabled} className={`min-h-11 max-sm:flex-1 px-4 py-2 text-sm font-medium rounded-lg text-white disabled:opacity-40 disabled:cursor-not-allowed focus-visible:outline-2 focus-visible:outline-offset-2 ${danger ? 'bg-rose-700 hover:bg-rose-800 focus-visible:outline-rose-700' : 'bg-blue-600 hover:bg-blue-700 focus-visible:outline-blue-600'}`}>
            {busy ? <Busy>Saving…</Busy> : action}
          </button>
        </div>
      </div>
    </div>
  )
}

function CloseDialog({ job, busy, onCancel, onClose }) {
  const [reason, setReason] = useState('')
  const n = job.waiting
  return (
    <Dialog danger title={`Why are you closing "${job.title}"?`} busy={busy} onCancel={onCancel} action="Close job"
      onAction={() => onClose(reason)} disabled={!reason}>
      <div role="radiogroup" aria-label="Reason" className="mt-3 grid gap-2">
        {CLOSE_REASONS.map(([key, label, hint]) => {
          // 7 Dec (exploratory testing X21): offered only once someone is Accepted (the server refuses it before)
          const off = key === 'filled_skillmap' && job.accepted === 0
          return (
            <label key={key} className={`flex items-start gap-3 border rounded-xl px-3.5 py-2.5 ${off ? 'opacity-55 cursor-not-allowed border-slate-200'
              : `cursor-pointer ${reason === key ? 'border-blue-600 bg-blue-50' : 'border-slate-200 hover:border-blue-300'}`}`}>
              <input type="radio" name="close-reason" checked={reason === key} disabled={off} onChange={() => setReason(key)} className="mt-1 accent-blue-700" />
              <span><span className="block text-sm font-medium text-slate-900">{label}</span><span className="block text-xs text-slate-500">
                {off ? 'Mark the person you hired as Accepted first' : hint}</span></span>
            </label>
          )
        })}
      </div>
      <div role="note" className="mt-4 flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-3 text-sm leading-relaxed text-amber-900">
        <svg aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="m10.3 3.9-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3.1l-8-14a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4m0 4h.01" /></svg>
        <p>{n > 0 ? `The ${n} applicant${n === 1 ? '' : 's'} still waiting will see "Not selected" with this reason.` : 'Students will no longer see this job.'}</p>
      </div>
    </Dialog>
  )
}

// 25 Oct (her review: "rules for stop and take applications again"): both ask first and say what happens. The
// decision date never moves with them (it's the promise to people who already applied; restarting can't be used to
// delay). Taking applications again is offered only before the date passes; with a week or less left it says so.
const daysLeft = (iso) => Math.ceil((new Date(iso).getTime() - Date.now()) / 86400000)
function StopDialog({ job, stopped, busy, onCancel, onConfirm }) {
  const left = daysLeft(job.decide_by)
  const date = <b className="font-semibold text-slate-800 whitespace-nowrap">{fmtDate(job.decide_by)}</b>
  return (
    <Dialog fit title={stopped ? `Stop new applications for "${job.title}"?` : `Take applications again for "${job.title}"?`}
      busy={busy} onCancel={onCancel} action={stopped ? 'Stop new applications' : 'Take applications again'} onAction={onConfirm}>
      <ul className="mt-3 space-y-2 text-sm text-slate-600 list-disc pl-5">
        {stopped ? <>
          <li>Students stop seeing it in Job Matches and cannot apply.</li>
          <li>Existing applicants keep their place. Decision date: {date}.</li>
          <li>You can take applications again any time before {date}.</li>
        </> : <>
          <li>It shows in Job Matches again, marked "Apply on SkillMap".</li>
          <li>New applicants get the same decision date, {date} ({left <= 0 ? 'today' : `${left} day${left === 1 ? '' : 's'} left`}). Restarting does not move it.</li>
          {left <= 7 && <li className="text-amber-800">That's a week or less for new applicants. If you need more time, use "Move decision date" (once, up to 2 weeks).</li>}
        </>}
      </ul>
    </Dialog>
  )
}

// Moving the decision date (14 Oct): once, by 1 or 2 weeks, with a reason the applicants see.
// 25 Oct (her review: "a rule for delay, a limit"): the limits are written out, each option shows the new date, and
// the date can only be moved before it passes (the server refuses after; the menu hides the option)
const REASON_MAX = 200
const later = (iso, days) => new Date(new Date(iso).getTime() + days * 86400000).toISOString()
function ExtendDialog({ job, busy, onCancel, onExtend }) {
  const [days, setDays] = useState(7)
  const [reason, setReason] = useState('')
  const short = reason.trim().length < 5
  return (
    <Dialog wide title={`Move the decision date for "${job.title}"?`} busy={busy} onCancel={onCancel} action="Move the date"
      onAction={() => onExtend(days, reason)} disabled={short}>
      <p className="text-sm text-slate-600 mt-1.5">Now <b className="font-semibold text-slate-800 whitespace-nowrap">{fmtDate(job.decide_by)}</b>.
        You can move it <b className="font-semibold text-slate-800">once</b>, by <b className="font-semibold text-slate-800">up to 2 weeks</b>, and only before this date passes.</p>
      <div className="mt-3 grid grid-cols-2 gap-2">
        {[[7, '1 week later'], [14, '2 weeks later']].map(([d, label]) => (
          <button key={d} type="button" aria-pressed={days === d} onClick={() => setDays(d)}
            className={`min-w-0 text-sm font-medium rounded-xl px-2 py-3 border ${days === d ? 'bg-blue-600 border-blue-600 text-white' : 'bg-white border-slate-300 text-slate-700 hover:border-blue-300'}`}>
            <span className="block">{label}</span>
            <span className={`block mt-1 whitespace-nowrap text-xs ${days === d ? 'text-blue-100' : 'text-slate-500'}`}>{fmtDate(later(job.decide_by, d))}</span></button>
        ))}
      </div>
      <label className="block mt-3">
        <span className="text-sm font-medium text-slate-700">Reason for changing the date</span>
        <span className="block mt-1 text-xs text-slate-500">Applicants will see this reason. Enter at least 5 characters.</span>
        <input value={reason} maxLength={REASON_MAX} onChange={e => setReason(e.target.value)} placeholder="e.g. Interviews are taking longer than planned"
          className="mt-1 w-full text-sm border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500" />
        <span className="block text-xs text-slate-500 mt-1 text-right">{reason.length} / {REASON_MAX}</span>
      </label>
      <p className="text-xs text-slate-500 mt-1">Applicants still waiting see the new date and your reason; your original date stays on record.</p>
    </Dialog>
  )
}

export function MyJobs() {
  const { state } = useLocation()
  const [jobs, setJobs] = useState(null)
  const [tab, setTab] = useState('open')
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState('newest')
  const [busy, setBusy] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState(state?.posted ? `"${state.posted}" is live in students' Job Matches.`
    : state?.saved ? `Changes to "${state.saved}" are saved. Students see them in Job Matches now.` : '')
  // 12 Oct (flow review): after publishing, how many visible graduates already fit, so the next step is clear
  const [fitNote] = useState(state?.posted && state.fit > 0 ? state.fit : 0)
  const [fitAll] = useState(state?.posted && state.fitAll > 0 ? state.fitAll : 0)   // 24 Oct: have every required skill
  const [askClose, setAskClose] = useState(null)       // the job being closed (a reason is asked)
  const [askExtend, setAskExtend] = useState(null)     // the job whose decision date is being moved
  const [askStop, setAskStop] = useState(null)         // { job, stopped }: stopping or restarting, asked first
  // 25 Oct (her review: green banners stayed and pushed the list down): "done" messages after an action are a short
  // toast at the bottom that closes itself. The banner is kept only for arriving after posting or saving (it has a
  // link to act on), and it now has a close button.
  const toast = useToast()

  useEffect(() => {
    if (state?.posted || state?.saved) window.history.replaceState({}, '')     // the "is live" note shows once, not after a reload
    api.get('/employer/jobs').then(res => setJobs(res.data)).catch(err => setError(errText(err, "Could not load your jobs.")))
  }, [state?.posted, state?.saved])

  // 14 Oct: one call for every change to a job's state, with the message that says what students now see
  const change = (job, body, done) => {
    setBusy(job.id); setError(''); setNotice('')
    return api.patch(`/employer/jobs/${job.id}`, body)
      .then(res => { setJobs(prev => prev.map(j => j.id === job.id ? res.data : j)); toast.show(typeof done === 'function' ? done(res.data) : done); setAskClose(null) })
      .catch(err => setError(errText(err, "Could not change the job. Please try again.")))
      .finally(() => setBusy(null))
  }
  const close = (job, reason) => change(job, { closed: true, reason },
    `"${job.title}" is closed.${job.waiting ? ` ${job.waiting} waiting applicant${job.waiting === 1 ? ' sees' : 's see'} "Not selected" with your reason.` : ''}`)
  // 7 Dec (exploratory testing X22): applicants the close marked "Not selected" are put back where they were
  const reopen = (job) => change(job, { closed: false }, (res) => `"${job.title}" is open again.${res?.restored
    ? ` ${res.restored} applicant${res.restored === 1 ? ' closed out by closing it is' : 's closed out by closing it are'} back to where they were.` : ''}`)
  const stop = (job, stopped) => change(job, { stopped }, stopped
    ? `"${job.title}" no longer takes new applications. Applicants are still waiting for your decision by ${fmtDate(job.decide_by)}.`
    : `"${job.title}" takes applications again. Decision date: ${fmtDate(job.decide_by)}.`).then(() => setAskStop(null))
  const extend = (job, days, reason) => {
    setBusy(job.id); setError(''); setNotice('')
    api.post(`/employer/jobs/${job.id}/extend`, { days, reason })
      .then(res => { setJobs(prev => prev.map(j => j.id === job.id ? res.data : j)); setAskExtend(null)
        toast.show(`New decision date for "${job.title}": ${fmtDate(res.data.decide_by)}. Applicants see it with your reason.`) })
      .catch(err => { setAskExtend(null); setError(errText(err, "Could not move the date. Please try again.")) })
      .finally(() => setBusy(null))
  }
  const open = (jobs || []).filter(j => j.status === 'open')
  const closed = (jobs || []).filter(j => j.status !== 'open')
  const search = query.trim().toLocaleLowerCase()
  const dateValue = value => {
    const time = Date.parse(value)
    return Number.isFinite(time) ? time : null
  }
  const shown = (tab === 'open' ? open : closed)
    .filter(job => !search || [job.title, job.location, job.category].filter(Boolean).join(' ').toLocaleLowerCase().includes(search))
    .sort((a, b) => {
      const key = sort === 'decision' ? 'decide_by' : 'posted_at'
      const first = dateValue(a[key]), second = dateValue(b[key])
      if (first === null || second === null) return first === second ? 0 : first === null ? 1 : -1
      return (sort === 'newest' ? second - first : first - second) || String(a.id).localeCompare(String(b.id))
    })
  const strip = useRef(null)

  // 19 Nov: one copy of each cell, used by the laptop table and the phone cards, so the two never drift apart
  const applicantsOf = (j) => (
    <>
      {j.applicants
        ? <span className="whitespace-nowrap"><b className="font-semibold text-slate-900">{j.applicants}</b> applicant{j.applicants === 1 ? '' : 's'}</span>
        : <span className="text-slate-500">None yet</span>}
      {j.new_applicants > 0
        ? <span className="to-review"><i aria-hidden="true" />{j.new_applicants} to review</span>
        : j.applicants > 0 && <span className="block text-xs text-slate-500 mt-0.5">all reviewed</span>}
    </>
  )
  const badgesOf = (j) => (
    <>
      {j.status === 'hidden' && <SpecialBadge>Hidden by the career office</SpecialBadge>}
      {j.status === 'open' && j.stopped && <SpecialBadge>{j.deadline_passed ? 'Decision date passed · applications paused' : 'Not taking applications'}</SpecialBadge>}
    </>
  )
  // 13 Oct (her pick after research, references.md "Editing a published job"): the row's main action, then a ⋯ menu
  // beside it, like Indeed's menu beside each job
  const actionsOf = (j, align = '') => (
    <div className={`job-acts flex items-center gap-2 ${align}`}>
      <Link to={`/employer/jobs/${j.id}`} className="head-cta h-8 px-3 text-sm whitespace-nowrap">View applicants</Link>
      {j.status !== 'hidden' && <Link to={`/employer/jobs/${j.id}/edit`} aria-label={`Edit ${j.title}`} className="acad-btn edit h-8 px-3 text-sm whitespace-nowrap">
        <svg aria-hidden="true" className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" /></svg>Edit</Link>}
      {j.status !== 'hidden' && (
        <RowMenu label={`More actions for ${j.title}`} disabled={busy === j.id} items={[
          ...(j.status === 'open' ? [
            ...(j.stopped ? (j.past_date ? [] : [{ label: 'Take applications again', onSelect: () => setAskStop({ job: j, stopped: false }) }])
              : [{ label: 'Stop new applications', onSelect: () => setAskStop({ job: j, stopped: true }) }]),
            ...(!j.decide_extended && !j.past_date ? [{ label: 'Move decision date', onSelect: () => setAskExtend(j) }] : []),
            { label: 'Close job', danger: true, onSelect: () => setAskClose(j) },
          ] : [{ label: 'Reopen job', success: true, onSelect: () => reopen(j) }]),
        ]} />
      )}
    </div>
  )

  return (
    <>
      <PageHeader>
        {/* 12 Oct (her review): same header as the other pages (eyebrow, title, one line).
            19 Nov (her approved mock review/page-headers.html): the counts that matter to an employer in one strip
            (open jobs, applicants waiting for a status, all applicants) and Post a job as the page's one main action */}
        <div className="pb-5 flex flex-wrap items-center gap-x-6 gap-y-3">
          <div className="min-w-0 flex-1 max-sm:basis-0!">
            <p className="text-[11px] font-semibold text-blue-600 uppercase tracking-widest mb-2">My Jobs</p>
            <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Your job posts</h1>
            <p className="text-sm text-slate-500 mt-1">Posted jobs appear in students' Job Matches straight away, marked "Apply on SkillMap".</p>
          </div>
          {jobs && jobs.length > 0 && <HeadStats items={[
            [open.length, 'Open', 'blue'],
            [open.reduce((n, j) => n + (j.new_applicants || 0), 0), 'To review', open.some(j => j.new_applicants > 0) ? 'todo' : ''],
            [(jobs || []).reduce((n, j) => n + (j.applicants || 0), 0), 'Applicants'],
          ]} />}
          <Link to="/employer/post" className="head-cta max-sm:order-2">{/* phones: at the title's right (her review) */}
            <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round"><path d="M12 5v14M5 12h14" /></svg>
            Post a job
          </Link>
        </div>
      </PageHeader>

      <div className="flex-1 min-h-0 overflow-y-auto px-8 py-6 max-sm:pb-4 flex flex-col gap-4">
        {notice && <div role="status" className="flex items-start gap-3 text-sm text-emerald-900 bg-emerald-50 border border-emerald-300 border-l-4 border-l-emerald-600 rounded-xl px-4 py-3 shadow-sm">
          <span aria-hidden="true" className="mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-white"><svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 4 4L19 6" /></svg></span>
          <div className="flex-1 min-w-0">
          <p className="font-semibold text-emerald-950">{state?.posted ? 'Job published' : 'Changes saved'}</p>
          <p className="mt-0.5 leading-relaxed">{notice}
          {fitNote > 0 && notice.includes('is live') && <> {fitAll > 0
            ? `${fitAll} graduate${fitAll === 1 ? ' already has' : 's already have'} all its required skills.`
            : `${fitNote} graduate${fitNote === 1 ? ' already has' : 's already have'} at least half of its required skills.`} <Link to="/dashboard" className="font-semibold underline">Invite them from your Dashboard</Link></>}</p>
          </div>
          <button type="button" onClick={() => setNotice('')} aria-label="Dismiss notification" className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-xl text-emerald-800 hover:bg-emerald-100 focus-visible:outline-2 focus-visible:outline-emerald-700">×</button>
        </div>}
        {askClose && <CloseDialog job={askClose} busy={busy === askClose.id} onCancel={() => setAskClose(null)}
          onClose={(reason) => close(askClose, reason)} />}
        {askStop && <StopDialog job={askStop.job} stopped={askStop.stopped} busy={busy === askStop.job.id}
          onCancel={() => setAskStop(null)} onConfirm={() => stop(askStop.job, askStop.stopped)} />}
        {askExtend && <ExtendDialog job={askExtend} busy={busy === askExtend.id} onCancel={() => setAskExtend(null)}
          onExtend={(days, reason) => extend(askExtend, days, reason)} />}
        <ErrorNotice>{error}</ErrorNotice>
        {jobs === null && !error && <><LoadingLabel>Loading your jobs…</LoadingLabel><CardSkeleton rows={5} /></>}
        {jobs?.length === 0 && (
          <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center">
            <h2 className="text-base font-semibold text-slate-900">No jobs posted yet</h2>
            <p className="text-sm text-slate-500 mt-1">Write your ad, check the skills SkillMap reads from it, and publish. Graduates are matched on those skills.</p>
            <Link to="/employer/post" className="inline-block mt-4 px-4 py-2 text-sm font-medium rounded-lg bg-blue-600 text-white hover:bg-blue-700">Post your first job</Link>
          </div>
        )}
        {jobs?.length > 0 && (
          <>
            <div className="filter-bar flex flex-wrap items-center gap-3">
              <div className="relative w-80 max-w-full min-w-0 max-sm:w-full">
                <svg aria-hidden="true" className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="10.5" cy="10.5" r="6.5" /><path d="m16 16 4 4" /></svg>
                <input type="search" aria-label="Search your jobs" value={query} onChange={event => setQuery(event.target.value)} placeholder="Search jobs" className="min-h-11 w-full rounded-xl border border-line bg-white py-2 pl-9 pr-3 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
              </div>
            <div role="tablist" aria-label="Job status" className="fchips x-scroll flex gap-2">
              {[['open', 'Open', open.length], ['closed', 'Closed', closed.length]].map(([key, text, n]) => (
                <button key={key} role="tab" aria-selected={tab === key} onClick={() => setTab(key)}
                  className={`text-sm font-medium px-3.5 py-1.5 rounded-full border ${tab === key
                    ? 'bg-blue-600 border-blue-600 text-white' : 'bg-white border-slate-200 text-slate-600 hover:border-blue-300'}`}>{text}<span className="tab-n">{n}</span></button>
              ))}
            </div>
              <label className="flex items-center gap-2 text-sm text-muted ml-auto max-sm:ml-0 max-sm:w-full">
                <span className="shrink-0">Sort by</span>
                <select aria-label="Sort jobs" value={sort} onChange={event => setSort(event.target.value)} className="min-h-11 min-w-0 sm:w-56 rounded-xl border border-line bg-white px-3 py-2 text-sm text-ink focus:outline-none focus:ring-2 focus:ring-blue-500 max-sm:flex-1">
                  <option value="newest">Newest posted</option>
                  <option value="oldest">Oldest posted</option>
                  <option value="decision">Decision date: soonest</option>
                </select>
              </label>
            </div>
            <p role="status" className="sr-only">{shown.length} {tab} jobs shown{search ? ` for ${query.trim()}` : ''}.</p>
            {/* 21 Oct (her report: in a narrow window the Job column was squeezed to nothing; then "fixed header"): the
                table keeps a minimum width; the column titles sit in their own strip and only the rows scroll under them,
                up and down and, in a narrow window, sideways (the strip follows), as on the admin's Users page */}
            <div className="min-h-0 flex flex-col bg-white border border-slate-200 rounded-2xl overflow-hidden max-lg:hidden">
              {/* 12 Oct (her review): the Job column takes the spare width; the others are fixed, so no wide gaps; every
                  column left-aligned and the actions are buttons. 20 Oct (her pick T2): no Status column (the tab already
                  says Open / Closed; a badge beside the title only for the special states); the decision date is its own
                  column with the days left (closed tab: when and why it closed); applicants show "to review" in blue */}
              <div ref={strip} aria-hidden="true" className="tbl-head shrink-0 overflow-hidden scrollbar-gutter-stable bg-slate-50 border-b border-slate-200">
                <table className="w-full min-w-200 text-sm table-fixed">
                  {JOB_COLS}
                  <thead className="text-left text-xs font-semibold text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Job</th>
                      <th className="px-5 py-3">Applicants</th>
                      <th className="px-5 py-3">{tab === 'open' ? 'Decide by' : 'Closed'}</th>
                      <th className="px-5 py-3">Skills</th>
                      <th className="px-5 py-3"></th>
                    </tr>
                  </thead>
                </table>
              </div>
              <div className="relative min-h-0 overflow-auto scrollbar-gutter-stable"
                onScroll={e => { if (strip.current) strip.current.scrollLeft = e.currentTarget.scrollLeft }}>
              <table className="w-full min-w-200 text-sm table-fixed">
                {JOB_COLS}
                {/* real column titles for screen readers; the visible ones are the strip above */}
                <thead>
                  <tr>{['Job', 'Applicants', tab === 'open' ? 'Decide by' : 'Closed', 'Skills', 'Actions'].map(n =>
                    <th key={n} scope="col" className="p-0 h-0"><span className="sr-only">{n}</span></th>)}</tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {shown.map(j => (
                    <tr key={j.id} className="hover:bg-blue-50/40">
                      <td className="px-5 py-3.5">
                        <div className="min-w-0">
                          {j.status === 'hidden' ? <p className="font-medium text-slate-900 wrap-anywhere">{j.title}</p>
                            : <Link to={`/employer/jobs/${j.id}/edit`} title={`Open ${j.title}`} className="job-open font-medium wrap-anywhere">{j.title}</Link>}
                        </div>
                        <p className="text-xs text-slate-500 mt-0.5">{[j.location, j.category].filter(Boolean).join(' · ')}<span className="block">Posted {fmtDate(j.posted_at)}</span></p>
                        <div className="mt-1 flex flex-col gap-1 empty:hidden">{badgesOf(j)}</div>
                      </td>
                      {/* 12 Oct: the total, and how many still wait for a status */}
                      {/* 19 Nov (her review: "1 · 1 to review" looked squeezed): two calm lines like "Decide by": the
                          number, then what needs you (a coral dot) or "all reviewed" */}
                      <td className="px-5 py-3.5 text-slate-600">
                        {applicantsOf(j)}
                      </td>
                      <td className="px-5 py-3.5"><DecideCell j={j} /></td>
                      <td className="px-5 py-3.5 text-xs text-slate-600"><JobSkills job={j} /></td>
                      <td className="px-5 py-3.5 whitespace-nowrap">
                        {/* 13 Oct (her pick after research, references.md "Editing a published job"): the row's main action,
                            then a ⋯ menu beside it, like Indeed's menu beside each job */}
                        {actionsOf(j, 'justify-end')}
                      </td>
                    </tr>
                  ))}
                  {shown.length === 0 && (
                    <tr><td colSpan={5} className="px-5 py-8 text-center text-sm text-slate-500">
                      {search ? 'No jobs match your search. Try a different title, location or category.' : tab === 'open' ? 'No open jobs.' : 'No closed jobs.'}
                    </td></tr>
                  )}
                </tbody>
              </table>
              </div>
            </div>
            {/* 19 Nov (her pick): on a phone the five columns can't fit, so each job is a card with the same facts:
                title and badges, where and when, applicants beside the decision date, the skills, then its actions */}
            <ul className="lg:hidden m-0 p-0 list-none flex flex-col gap-3" aria-label={tab === 'open' ? 'Open jobs' : 'Closed jobs'}>
              {shown.map(j => (
                <li key={j.id} className="bg-white border border-slate-200 rounded-2xl px-4 py-3.5">
                  {j.status === 'hidden' ? <p className="m-0 font-semibold text-slate-900">{j.title}</p>
                    : <Link to={`/employer/jobs/${j.id}/edit`} className="job-open font-semibold">{j.title}</Link>}
                  <p className="m-0 mt-1 text-xs text-slate-500">{[j.location, j.category].filter(Boolean).join(' · ')}<span className="block">Posted {fmtDate(j.posted_at)}</span></p>
                  <div className="flex flex-wrap gap-1.5 mt-1 empty:hidden">{badgesOf(j)}</div>
                  {/* 30 Nov (her pick): three columns, Applicants · Decide by · Skills, so the skills don't take their own rows */}
                  <dl className="m-0 mt-3 grid grid-cols-3 gap-3 text-sm">
                    <div className="min-w-0"><dt className="text-xs font-semibold text-slate-500">Applicants</dt><dd className="m-0 mt-0.5 text-slate-600">{applicantsOf(j)}</dd></div>
                    <div className="min-w-0"><dt className="text-xs font-semibold text-slate-500">{tab === 'open' ? 'Decide by' : 'Closed'}</dt><dd className="m-0 mt-0.5"><DecideCell j={j} /></dd></div>
                    <div className="min-w-0"><dt className="text-xs font-semibold text-slate-500">Skills</dt><dd className="m-0 mt-0.5 text-xs text-slate-600"><JobSkills job={j} /></dd></div>
                  </dl>
                  <div className="mt-3 pt-3 border-t border-slate-100">{actionsOf(j, 'justify-end')}</div>
                </li>
              ))}
              {shown.length === 0 && <li className="bg-white border border-slate-200 rounded-2xl px-4 py-6 text-center text-sm text-slate-500">{search ? 'No jobs match your search. Try a different title, location or category.' : tab === 'open' ? 'No open jobs.' : 'No closed jobs.'}</li>}
            </ul>
          </>
        )}
      </div>
      {toast.ui}
    </>
  )
}

export default function EmployerHome() {
  const { user } = useAuth()
  if (user?.employer_status === 'approved') return <EmployerDashboard />
  return <div className="flex flex-col h-[calc(100dvh-var(--bar-h))]"><Waiting status={user?.employer_status} company={user?.company_name} /></div>
}
